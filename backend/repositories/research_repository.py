"""Read the Phase 3 research output (models/covidpred-repro-v1/metrics.json).

The file is optional: it exists only after `python -m research.covidpred_reproduction`
has been run with --published-model-dir. A missing file is an expected state, not a crash.
"""

import json
import logging
from pathlib import Path

logger = logging.getLogger("germ_detective.research")

DEFAULT_METRICS_PATH = Path(__file__).resolve().parent.parent / "models" / "covidpred-repro-v1" / "metrics.json"


class ResearchResultsMissing(Exception):
    pass


def load_covidpred_metrics(path: Path = DEFAULT_METRICS_PATH) -> dict:
    if not path.exists():
        raise ResearchResultsMissing(f"stage=load_research file not found: {path.name}")
    metrics = json.loads(path.read_text(encoding="utf-8"))
    if not metrics.get("published_models", {}).get("all_features"):
        raise ResearchResultsMissing("stage=load_research published model results missing; "
                                     "rerun with --published-model-dir")
    logger.info("stage=load_research status=ok generated=%s", metrics.get("generated"))
    return metrics
