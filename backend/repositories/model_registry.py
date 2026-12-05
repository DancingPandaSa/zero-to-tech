"""Load models/registry.json: which models exist and whether they may be used."""

import json
import logging
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger("germ_detective.models")

DEFAULT_REGISTRY_PATH = Path(__file__).resolve().parent.parent / "models" / "registry.json"


class ModelEntry(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    id: str
    target: str
    version: str
    features: list[str] = Field(min_length=1)
    # Only a model that meets every criterion in docs/germ-detective/research.md §5.3
    # may be set to true. Nothing else in the code can turn a score into a prediction.
    approved_for_prediction: bool = Field(False, alias="approvedForPrediction")


def load_registry(path: Path = DEFAULT_REGISTRY_PATH) -> list[ModelEntry]:
    entries = [ModelEntry.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    approved = sum(entry.approved_for_prediction for entry in entries)
    logger.info("stage=load_registry status=ok models=%d approved=%d", len(entries), approved)
    return entries
