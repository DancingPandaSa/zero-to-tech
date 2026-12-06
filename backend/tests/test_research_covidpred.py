"""Research code (Phase 3). Synthetic rows only: the real dataset is never needed for tests."""

import math

import pytest

# Research dependencies are optional (requirements-research.txt): skip, don't fail, without them.
np = pytest.importorskip("numpy", reason="research dependencies: pip install -r requirements-research.txt")
pytest.importorskip("sklearn", reason="research dependencies: pip install -r requirements-research.txt")

from research import covidpred_data as data  # noqa: E402
from research import metrics  # noqa: E402


def row(**overrides):
    base = {"test_date": "2020-03-25", "cough": "0", "fever": "0", "sore_throat": "0", "shortness_of_breath": "0",
            "head_ache": "0", "corona_result": "negative", "age_60_and_above": "No", "gender": "female",
            "test_indication": "Other"}
    return {**base, **overrides}


def as_dict(vector):
    return dict(zip(data.FEATURES, vector))


class TestEncoding:
    def test_symptoms_age_sex(self):
        encoded = as_dict(data.encode_row(row(cough="1", fever="1", age_60_and_above="Yes", gender="male")))
        assert encoded["Cough"] == 1 and encoded["Fever"] == 1 and encoded["Headache"] == 0
        assert encoded["Age_60+"] == 1 and encoded["Male"] == 1

    def test_missing_stays_missing_not_no(self):
        encoded = as_dict(data.encode_row(row(cough="None", age_60_and_above="", gender="None")))
        assert math.isnan(encoded["Cough"]) and math.isnan(encoded["Age_60+"]) and math.isnan(encoded["Male"])

    @pytest.mark.parametrize("indication, expected", [("Contact with confirmed", 1), ("Abroad", 0), ("Other", 0)])
    def test_only_confirmed_contact_counts(self, indication, expected):
        assert as_dict(data.encode_row(row(test_indication=indication)))["Contact_with_confirmed"] == expected

    def test_unexpected_value_fails_loudly(self):
        with pytest.raises(ValueError, match="stage=encode"):
            data.encode_row(row(fever="maybe"))


class TestDataset:
    def test_keeps_rows_the_paper_kept(self):
        rows = [row(corona_result="positive"), row(), row(corona_result="other"), row(gender="None"), row(gender=""),
                row(cough="None")]
        dataset = data.build_dataset(rows)
        assert len(dataset) == 3                      # "other" and missing sex dropped
        assert dataset.y.tolist() == [1, 0, 0]
        assert math.isnan(dataset.X[2, data.FEATURES.index("Cough")])   # missing symptom kept

    def test_between_is_inclusive_and_select_keeps_order(self):
        dataset = data.build_dataset([row(test_date=d) for d in ("2020-03-21", "2020-03-22", "2020-03-31", "2020-04-01")])
        window = dataset.between(*data.TRAIN_VALIDATION_DATES)
        assert list(window.dates) == ["2020-03-22", "2020-03-31"]
        assert window.select(data.BALANCED_FEATURES).X.shape == (2, 5)
        assert window.select(data.BALANCED_FEATURES).features == data.BALANCED_FEATURES

    def test_empty_input(self):
        assert len(data.build_dataset([])) == 0


class TestMetrics:
    y = np.array([0, 0, 0, 1, 1, 0, 1, 0])
    p = np.array([0.1, 0.2, 0.05, 0.9, 0.8, 0.3, 0.4, 0.15])

    def test_threshold_counts(self):
        result = metrics.at_threshold(self.y, self.p, 0.35)
        assert result == {"threshold": 0.35, "sensitivity": 1.0, "specificity": 1.0, "ppv": 1.0, "npv": 1.0}
        nothing_positive = metrics.at_threshold(self.y, self.p, 0.95)
        assert nothing_positive["sensitivity"] == 0.0 and nothing_positive["ppv"] is None

    def test_at_sensitivity_picks_highest_threshold_reaching_target(self):
        assert metrics.at_sensitivity(self.y, self.p, 0.66)["threshold"] == 0.8

    def test_calibration_table_shows_miscalibration(self):
        y = np.array([1] * 9 + [0])          # 90% positive …
        p = np.full(10, 0.25)                # … but the score says 25%
        (only_bin,) = metrics.calibration_table(y, p)
        assert only_bin == {"bin": [0.2, 0.3], "n": 10, "mean_score": 0.25, "observed_positive_rate": 0.9}

    def test_calibration_edges(self):
        table = metrics.calibration_table(np.array([0, 1]), np.array([0.0, 1.0]))
        assert [b["bin"] for b in table] == [[0.0, 0.1], [0.9, 1.0]]

    def test_bootstrap_ci_brackets_value_and_can_be_skipped(self):
        rng = np.random.default_rng(0)
        y = rng.integers(0, 2, 400)
        p = np.clip(y * 0.4 + rng.random(400) * 0.6, 0, 1)
        low, high = metrics.bootstrap_ci(y, p, metrics.roc_auc_score, 200, seed=1)
        assert low <= metrics.roc_auc_score(y, p) <= high
        assert metrics.bootstrap_ci(y, p, metrics.roc_auc_score, 0, seed=1) is None

    def test_evaluate_report_shape(self):
        report = metrics.evaluate(self.y, self.p, resamples=50)
        assert report["n"] == 8 and report["positives"] == 3 and report["prevalence"] == 0.375
        assert set(report) >= {"auroc", "auprc", "brier", "calibration", "thresholds", "paper_operating_points"}


def test_training_runs_on_synthetic_data():
    pytest.importorskip("lightgbm")
    from research.covidpred_reproduction import train

    rng = np.random.default_rng(0)
    rows = [row(cough=str(c), fever=str(f), corona_result="positive" if rng.random() < 0.1 + 0.6 * f else "negative")
            for c, f in rng.integers(0, 2, (600, 2))]
    booster = train(data.build_dataset(rows), seed=0)
    assert booster.best_iteration >= 1
