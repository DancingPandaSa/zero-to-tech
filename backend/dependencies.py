"""Build services once and hand them to routers through FastAPI's Depends.

Tests replace these with app.dependency_overrides.
"""

import logging
from functools import lru_cache

from fastapi import Depends

from repositories.knowledge_repository import MedicalKnowledge, load_knowledge
from errors import ApiError
from repositories.model_registry import load_registry
from repositories.research_repository import ResearchResultsMissing, load_covidpred_metrics
from services.analysis_service import AnalysisService
from services.prediction_service import PredictionService
from services.research_summary import summarize
from schemas.research import CovidpredResearchSummary
from repositories.surveillance_repository import SurveillanceRepository
from services.surveillance_service import SurveillanceService
from services.surveillance_outcomes_service import SurveillanceOutcomesService

# Adapters for approved models are registered here. None exist: the covidpred reproduction
# (Phase 3) failed calibration, so it is shown only as population-level research notes.
MODEL_ADAPTERS = {}


@lru_cache(maxsize=1)
def get_surveillance_service() -> SurveillanceService:
    # Lazy loading keeps an unavailable surveillance file from breaking existing pages.
    try:
        return SurveillanceService(SurveillanceRepository.load())
    except (OSError, ValueError, KeyError, TypeError) as error:
        logging.getLogger("germ_lab.surveillance.repository").exception(
            "stage=load_surveillance status=failed dataset=surveillance-v1")
        raise ApiError(503, "SURVEILLANCE_DATA_UNAVAILABLE", "The synthetic surveillance dataset is unavailable or invalid.") from error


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


def get_surveillance_outcomes_service(
    service: SurveillanceService = Depends(get_surveillance_service),
) -> SurveillanceOutcomesService:
    return SurveillanceOutcomesService(service.repository)
