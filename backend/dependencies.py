"""Build services once and hand them to routers through FastAPI's Depends.

Tests replace these with app.dependency_overrides.
"""

from functools import lru_cache

from repositories.knowledge_repository import MedicalKnowledge, load_knowledge
from repositories.model_registry import load_registry
from services.analysis_service import AnalysisService
from services.prediction_service import PredictionService

# Adapters for approved models are registered here (Phase 3). None exist yet.
MODEL_ADAPTERS = {}


@lru_cache(maxsize=1)
def get_knowledge() -> MedicalKnowledge:
    return load_knowledge()


@lru_cache(maxsize=1)
def get_analysis_service() -> AnalysisService:
    prediction_service = PredictionService(load_registry(), MODEL_ADAPTERS)
    return AnalysisService(get_knowledge(), prediction_service)
