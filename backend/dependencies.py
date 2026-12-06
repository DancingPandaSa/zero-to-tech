"""Build services once and hand them to routers through FastAPI's Depends.

Tests replace these with app.dependency_overrides.
"""

from functools import lru_cache

from repositories.knowledge_repository import MedicalKnowledge, load_knowledge
from errors import ApiError
from repositories.model_registry import load_registry
from repositories.research_repository import ResearchResultsMissing, load_covidpred_metrics
from services.analysis_service import AnalysisService
from services.prediction_service import PredictionService
from services.research_summary import summarize
from schemas.research import CovidpredResearchSummary

# Adapters for approved models are registered here. None exist: the covidpred reproduction
# (Phase 3) failed calibration, so it is shown only as population-level research notes.
MODEL_ADAPTERS = {}


@lru_cache(maxsize=1)
def get_knowledge() -> MedicalKnowledge:
    return load_knowledge()


@lru_cache(maxsize=1)
def get_analysis_service() -> AnalysisService:
    prediction_service = PredictionService(load_registry(), MODEL_ADAPTERS)
    return AnalysisService(get_knowledge(), prediction_service)


@lru_cache(maxsize=1)
def _covidpred_summary() -> CovidpredResearchSummary:
    return summarize(load_covidpred_metrics())


def get_covidpred_summary() -> CovidpredResearchSummary:
    try:
        return _covidpred_summary()   # lru_cache does not cache the exception, so a later run is picked up
    except ResearchResultsMissing as error:
        raise ApiError(404, "RESEARCH_NOT_AVAILABLE", "Research results have not been generated.") from error
