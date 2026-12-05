"""Turn structured features into per-disease predictions, guarded by the model registry.

Rules enforced here, in code:
1. A disease gets a value only from a model with approvedForPrediction = true.
2. A model runs only when every feature it needs is known. "unknown" and
   "uncertain" are missing values, never "absent".
3. Diseases are predicted independently; values do not have to sum to 1
   (co-infection is possible).
"""

from repositories.model_registry import ModelEntry
from schemas.symptoms import PredictionResult
from services.model_adapters.base import ModelAdapter

TARGETS = ("covid_19", "influenza_a", "influenza_b")
MISSING_VALUES = (None, "unknown", "uncertain")


class PredictionService:
    def __init__(self, registry: list[ModelEntry], adapters: dict[str, ModelAdapter]):
        approved = [entry for entry in registry if entry.approved_for_prediction]
        targets = [entry.target for entry in approved]
        if len(targets) != len(set(targets)):
            raise ValueError(f"more than one approved model for a target: {targets}")
        self._approved = {entry.target: entry for entry in approved}
        without_adapter = [entry.id for entry in self._approved.values() if entry.id not in adapters]
        if without_adapter:
            raise ValueError(f"approved models have no adapter: {without_adapter}")
        self._adapters = adapters

    def predict(self, features: dict[str, object]) -> dict[str, PredictionResult]:
        return {target: self._predict_target(target, features) for target in TARGETS}

    def _predict_target(self, target: str, features: dict[str, object]) -> PredictionResult:
        entry = self._approved.get(target)
        if entry is None:
            return PredictionResult(status="not_available", reason="no_validated_model")
        missing = [name for name in entry.features if features.get(name) in MISSING_VALUES]
        if missing:
            return PredictionResult(status="insufficient_data", reason="missing_features",
                                    model_id=entry.id, missing_features=missing)
        value = self._adapters[entry.id].predict_proba({name: features[name] for name in entry.features})
        return PredictionResult(status="ok", value=value, model_id=entry.id)


def overall_status(predictions: dict[str, PredictionResult]) -> str:
    statuses = {result.status for result in predictions.values()}
    if "ok" in statuses:
        return "ok"
    if "insufficient_data" in statuses:
        return "insufficient_data"
    return "no_validated_model"
