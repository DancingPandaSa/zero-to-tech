"""Reproduce Zoabi et al. 2021 (covidpred) and add the calibration evaluation the paper did not report.

Run from backend/:
    pip install -r requirements-research.txt
    python -m research.download_data
    python -m research.covidpred_reproduction [--published-model-dir DIR]

Input:   ver_006 (paper's data) and ver_0083 (later data) in research/data/.
Process: same date split and hyperparameters as the paper; early stopping on a 4:1
         stratified split of the training-validation dates; evaluate on the 1–7 April
         test week and on May–November 2020 (later period, to show drift).
Output:  models/covidpred-repro-v1/{metrics.json, model_all_features.txt, model_balanced_features.txt}

Not for use on people: these models stay out of `predictions`
(models/registry.json keeps approvedForPrediction false). See the model card.
"""

import argparse
import json
import logging
from datetime import date
from pathlib import Path

import lightgbm as lgb
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from research import covidpred_data as data
from research.download_data import DATA_DIR, FILES, ensure_file
from research.metrics import evaluate

logger = logging.getLogger("research.covidpred")

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "models" / "covidpred-repro-v1"
PAPER_FILE = "corona_tested_individuals_ver_006.english.csv.zip"
LATER_FILE = "corona_tested_individuals_ver_0083.english.csv.zip"
LATER_PERIOD = ("2020-05-01", "2020-11-12")   # after the last date in the paper's file

# Values listed in the paper's repository (hyperparameters.txt), not copied code.
PARAMS = {"objective": "binary", "metric": "auc", "num_leaves": 20, "min_data_in_leaf": 4,
          "feature_fraction": 0.2, "bagging_fraction": 0.8, "bagging_freq": 5, "learning_rate": 0.05,
          "verbose": -1}
MAX_ROUNDS = 603
EARLY_STOPPING_ROUNDS = 5
VALIDATION_FRACTION = 0.2   # paper: training and validation "at a ratio of 4:1"

# Training stops after a handful of rounds, so one run depends heavily on the random
# validation split. Report the spread over fixed seeds; keep the --seed model (chosen in
# advance, never the best test score, which would be selecting on the test set).
SENSITIVITY_SEEDS = tuple(range(20))

VARIANTS = {"all_features": data.FEATURES, "balanced_features": data.BALANCED_FEATURES}

PAPER_REPORTED = {
    "source": "Zoabi Y, Deri-Rozov S, Shomron N. npj Digit Med 2021;4:3. https://pmc.ncbi.nlm.nih.gov/articles/PMC7782717/",
    "train_validation": {"n": 51831, "positives": 4769},
    "test": {"n": 47401, "positives": 3624},
    "all_features": {"auroc": 0.90, "auroc_ci95": [0.892, 0.905], "auprc": 0.66, "auprc_ci95": [0.647, 0.678],
                     "operating_points": [{"sensitivity": 0.8730, "specificity": 0.7198},
                                          {"sensitivity": 0.8576, "specificity": 0.7918}]},
    "balanced_features": {"auroc": 0.862},
    "calibration": "not reported",
}


def train(train_set: data.Dataset, seed: int) -> lgb.Booster:
    X_fit, X_val, y_fit, y_val = train_test_split(train_set.X, train_set.y, test_size=VALIDATION_FRACTION,
                                                  stratify=train_set.y, random_state=seed)
    params = {**PARAMS, "seed": seed, "deterministic": True, "force_row_wise": True}
    names = [name.replace("+", "_plus") for name in train_set.features]   # LightGBM rejects "+" in names
    return lgb.train(params, lgb.Dataset(X_fit, y_fit, feature_name=names),
                     num_boost_round=MAX_ROUNDS,
                     valid_sets=[lgb.Dataset(X_val, y_val, feature_name=names)],
                     callbacks=[lgb.early_stopping(EARLY_STOPPING_ROUNDS, verbose=False)])


def seed_sensitivity(train_set: data.Dataset, test: data.Dataset, seeds=SENSITIVITY_SEEDS) -> dict:
    runs = []
    for seed in seeds:
        booster = train(train_set, seed)
        scores = booster.predict(test.X, num_iteration=booster.best_iteration)
        runs.append({"seed": seed, "best_iteration": booster.best_iteration,
                     "test_auroc": round(float(roc_auc_score(test.y, scores)), 4)})
    aucs = [run["test_auroc"] for run in runs]
    return {"test_auroc_min": min(aucs), "test_auroc_median": round(float(np.median(aucs)), 4),
            "test_auroc_max": max(aucs), "runs": runs}


def published_scores(model_path: Path, dataset: data.Dataset) -> np.ndarray:
    """Score with an original covidpred model file, read from outside this repository."""
    booster = lgb.Booster(model_file=str(model_path))
    return booster.predict(dataset.select(tuple(booster.feature_name())).X)


def split_summary(dataset: data.Dataset) -> dict:
    return {"n": len(dataset), "positives": int(dataset.y.sum()),
            "dates": [min(dataset.dates), max(dataset.dates)]}


def run(published_model_dir: Path | None, seed: int, resamples: int) -> dict:
    paper = data.build_dataset(data.read_rows(ensure_file(PAPER_FILE, FILES[PAPER_FILE])))
    train_validation = paper.between(*data.TRAIN_VALIDATION_DATES)
    test = paper.between(*data.TEST_DATES)
    later = data.build_dataset(data.read_rows(ensure_file(LATER_FILE, FILES[LATER_FILE]))).between(*LATER_PERIOD)
    logger.info("stage=split train_validation=%d test=%d later=%d", len(train_validation), len(test), len(later))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "generated": date.today().isoformat(), "seed": seed,
        "data": {"source": data.SOURCE, "paper_file": PAPER_FILE, "paper_file_sha256": FILES[PAPER_FILE],
                 "later_file": LATER_FILE, "later_file_sha256": FILES[LATER_FILE],
                 "rules": "positive/negative results only; rows without recorded sex dropped; missing symptoms kept as missing",
                 "train_validation": split_summary(train_validation), "test": split_summary(test),
                 "later_period": split_summary(later)},
        "training": {"params": PARAMS, "max_rounds": MAX_ROUNDS, "early_stopping_rounds": EARLY_STOPPING_ROUNDS,
                     "validation": f"stratified random {VALIDATION_FRACTION:.0%} of the training-validation dates",
                     "lightgbm": lgb.__version__},
        "paper_reported": PAPER_REPORTED,
        "reproduction": {}, "published_models": {},
    }

    for variant, features in VARIANTS.items():
        logger.info("stage=train status=start variant=%s", variant)
        booster = train(train_validation.select(features), seed)
        booster.save_model(str(OUTPUT_DIR / f"model_{variant}.txt"), num_iteration=booster.best_iteration)
        report["reproduction"][variant] = {
            "features": list(features), "best_iteration": booster.best_iteration,
            "test": evaluate(test.y, booster.predict(test.select(features).X, num_iteration=booster.best_iteration),
                             resamples, seed),
            "later_period": evaluate(later.y, booster.predict(later.select(features).X,
                                                              num_iteration=booster.best_iteration), 0),
            "seed_sensitivity": seed_sensitivity(train_validation.select(features), test.select(features)),
        }
        logger.info("stage=train status=ok variant=%s best_iteration=%d test_auroc=%s", variant,
                    booster.best_iteration, report["reproduction"][variant]["test"]["auroc"]["value"])

        if published_model_dir:
            model_path = published_model_dir / f"lgbm_model_{variant}.txt"
            report["published_models"][variant] = {
                "file": model_path.name,
                "test": evaluate(test.y, published_scores(model_path, test), resamples, seed),
                "later_period": evaluate(later.y, published_scores(model_path, later), 0),
            }

    (OUTPUT_DIR / "metrics.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    logger.info("stage=report status=ok path=%s", OUTPUT_DIR / "metrics.json")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--published-model-dir", type=Path,
                        help="folder holding the original lgbm_model_*.txt files (kept outside this repo)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--resamples", type=int, default=1000)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    run(args.published_model_dir, args.seed, args.resamples)


if __name__ == "__main__":
    main()
