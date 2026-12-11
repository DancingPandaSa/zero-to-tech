"""Discrimination and calibration metrics for a binary risk score.

Input:   true labels y (0/1) and scores p in [0, 1].
Process: AUROC, AUPRC, Brier score with bootstrap percentile 95% CIs (1000 resamples,
         same method as the paper); calibration table; sensitivity/specificity at thresholds.
Output:  plain dicts, ready for metrics.json.

Calibration matters here because the paper reports discrimination only. A score can rank
people well (high AUROC) and still be far from the real positive rate.
"""

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

BOOTSTRAP_RESAMPLES = 1000
CALIBRATION_BINS = 10
FIXED_THRESHOLDS = (0.1, 0.2, 0.3, 0.5)
# Operating points reported in the paper (sensitivity), to compare specificity.
PAPER_SENSITIVITIES = (0.8730, 0.8576)

METRICS = {"auroc": roc_auc_score, "auprc": average_precision_score, "brier": brier_score_loss}


def _round(value: float) -> float:
    return round(float(value), 4)


def bootstrap_ci(y: np.ndarray, p: np.ndarray, metric, resamples: int, seed: int) -> list[float] | None:
    """Percentile 95% CI; None when resamples is 0 (used for very large sets)."""
    if resamples == 0:
        return None
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(resamples):
        index = rng.integers(0, len(y), len(y))
        if y[index].min() == y[index].max():   # a resample with one class has no AUROC
            continue
        values.append(metric(y[index], p[index]))
    low, high = np.percentile(values, [2.5, 97.5])
    return [_round(low), _round(high)]


def calibration_table(y: np.ndarray, p: np.ndarray, bins: int = CALIBRATION_BINS) -> list[dict]:
    """Equal-width bins of the score; empty bins are left out."""
    edges = np.linspace(0, 1, bins + 1)
    index = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    table = []
    for b in range(bins):
        mask = index == b
        if mask.any():
            table.append({"bin": [_round(edges[b]), _round(edges[b + 1])], "n": int(mask.sum()),
                          "mean_score": _round(p[mask].mean()), "observed_positive_rate": _round(y[mask].mean())})
    return table


def at_threshold(y: np.ndarray, p: np.ndarray, threshold: float) -> dict:
    predicted = p >= threshold
    tp = int((predicted & (y == 1)).sum())
    fp = int((predicted & (y == 0)).sum())
    fn = int((~predicted & (y == 1)).sum())
    tn = int((~predicted & (y == 0)).sum())
    ratio = lambda a, b: _round(a / (a + b)) if a + b else None
    return {"threshold": _round(threshold), "sensitivity": ratio(tp, fn), "specificity": ratio(tn, fp),
            "ppv": ratio(tp, fp), "npv": ratio(tn, fn)}


def at_sensitivity(y: np.ndarray, p: np.ndarray, target: float) -> dict:
    """Highest threshold whose sensitivity reaches the target."""
    for threshold in sorted(np.unique(p), reverse=True):
        result = at_threshold(y, p, threshold)
        if result["sensitivity"] >= target:
            return {"target_sensitivity": target, **result}
    return {"target_sensitivity": target, **at_threshold(y, p, 0.0)}


def evaluate(y: np.ndarray, p: np.ndarray, resamples: int = BOOTSTRAP_RESAMPLES, seed: int = 0) -> dict:
    y, p = np.asarray(y, dtype=int), np.asarray(p, dtype=float)
    result = {"n": int(len(y)), "positives": int(y.sum()), "prevalence": _round(y.mean()),
              "mean_score": _round(p.mean())}
    for name, metric in METRICS.items():
        result[name] = {"value": _round(metric(y, p)), "ci95": bootstrap_ci(y, p, metric, resamples, seed)}
    result["calibration"] = calibration_table(y, p)
    result["thresholds"] = [at_threshold(y, p, t) for t in FIXED_THRESHOLDS]
    result["paper_operating_points"] = [at_sensitivity(y, p, s) for s in PAPER_SENSITIVITIES]
    return result
