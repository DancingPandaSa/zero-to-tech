"""Load and encode the Israeli Ministry of Health "tested individuals" data the way Zoabi et al. 2021 did.

Input:   a zip of corona_tested_individuals_*.english.csv (see download_data.py).
Process: keep positive/negative results, drop rows with missing sex, encode features,
         split by test date.
Output:  Dataset(X, y, dates) with features in FEATURES order; missing symptoms stay NaN
         (LightGBM handles missing values natively, as the paper states).

Why these rules: they reproduce the paper's set sizes exactly on ver_006
(train-validation 51,831 / 4,769 positive; test 47,401 / 3,624 positive).
The paper does not state them; they were inferred and checked against Table 1.
"""

import csv
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SOURCE = "Israeli Ministry of Health, https://data.gov.il/dataset/covid-19 (via github.com/nshomron/covidpred, English translation)"

# Same names and order as the published model files, so results are easy to compare.
FEATURES = ("Cough", "Fever", "Sore_throat", "Shortness_of_breath", "Headache", "Age_60+", "Male",
            "Contact_with_confirmed")
# The paper's "balanced" model drops symptoms whose reporting depended on the test result.
BALANCED_FEATURES = ("Cough", "Fever", "Age_60+", "Male", "Contact_with_confirmed")

SYMPTOM_COLUMNS = {"Cough": "cough", "Fever": "fever", "Sore_throat": "sore_throat",
                   "Shortness_of_breath": "shortness_of_breath", "Headache": "head_ache"}
MISSING = ("None", "")

# Paper: training-validation 22–31 March 2020, prospective test 1–7 April 2020 (inclusive).
TRAIN_VALIDATION_DATES = ("2020-03-22", "2020-03-31")
TEST_DATES = ("2020-04-01", "2020-04-07")


@dataclass(frozen=True)
class Dataset:
    X: np.ndarray          # float, shape (n, len(features)); NaN = missing
    y: np.ndarray          # int 0/1, 1 = positive RT-PCR
    dates: np.ndarray      # ISO date strings
    features: tuple[str, ...]

    def __len__(self) -> int:
        return len(self.y)

    def select(self, features: tuple[str, ...]) -> "Dataset":
        columns = [self.features.index(name) for name in features]
        return Dataset(self.X[:, columns], self.y, self.dates, features)

    def between(self, first: str, last: str) -> "Dataset":
        mask = (self.dates >= first) & (self.dates <= last)
        return Dataset(self.X[mask], self.y[mask], self.dates[mask], self.features)


def read_rows(zip_path: Path) -> list[dict[str, str]]:
    with zipfile.ZipFile(zip_path) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".csv") and not n.startswith("__MACOSX"))
        with archive.open(name) as raw:
            return list(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")))


def _binary(value: str, true_value: str = "1", false_value: str = "0") -> float:
    if value in MISSING:
        return np.nan
    if value == true_value:
        return 1.0
    if value == false_value:
        return 0.0
    raise ValueError(f"stage=encode unexpected value {value!r}")


def encode_row(row: dict[str, str]) -> list[float]:
    """One CSV row → feature vector in FEATURES order."""
    values = {name: _binary(row[column]) for name, column in SYMPTOM_COLUMNS.items()}
    values["Age_60+"] = _binary(row["age_60_and_above"], "Yes", "No")
    values["Male"] = _binary(row["gender"], "male", "female")
    # Only "Contact with confirmed" counts; "Abroad" and "Other" are not contact.
    values["Contact_with_confirmed"] = 1.0 if row["test_indication"] == "Contact with confirmed" else 0.0
    return [values[name] for name in FEATURES]


def build_dataset(rows: list[dict[str, str]]) -> Dataset:
    """Keep rows the paper kept: a positive or negative result and a recorded sex."""
    kept = [row for row in rows
            if row["corona_result"] in ("positive", "negative") and row["gender"] not in MISSING]
    return Dataset(
        X=np.array([encode_row(row) for row in kept], dtype=float).reshape(len(kept), len(FEATURES)),
        y=np.array([row["corona_result"] == "positive" for row in kept], dtype=int),
        dates=np.array([row["test_date"] for row in kept], dtype=object),
        features=FEATURES,
    )
