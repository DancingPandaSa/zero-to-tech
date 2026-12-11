"""Research notes (Phase 3): why Germ Detective shows no percentage. Read-only, no user input."""

from fastapi import APIRouter, Depends

from dependencies import get_covidpred_summary
from schemas.common import ErrorResponse
from schemas.research import CovidpredResearchSummary

router = APIRouter(prefix="/api/research", tags=["research"], responses={404: {"model": ErrorResponse}})


@router.get("/covidpred", response_model=CovidpredResearchSummary)
def covidpred(summary: CovidpredResearchSummary = Depends(get_covidpred_summary)):
    return summary
