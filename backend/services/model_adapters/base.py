"""Common interface for prediction models.

Every adapter maps the project's features to its model's inputs and returns a
score between 0 and 1, so any adapter can replace another.
"""

from typing import Protocol


class ModelAdapter(Protocol):
    model_id: str

    def predict_proba(self, features: dict[str, object]) -> float:
        """Return the model's score for the positive class. Inputs are complete (no unknowns)."""
        ...
