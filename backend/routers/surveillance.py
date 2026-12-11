"""Read-only patient-count endpoints for the separate synthetic Symptom Watch population."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from dependencies import get_surveillance_service, get_surveillance_outcomes_service
from schemas.common import ErrorResponse
from schemas.surveillance_outcomes import OutcomesQuery, OutcomesResponse
from services.surveillance_outcomes_service import SurveillanceOutcomesService
from schemas.surveillance import SummaryResponse, SurveillanceQuery, SymptomsResponse, TrendsResponse
from services.surveillance_service import SurveillanceService

router = APIRouter(prefix="/api/surveillance", tags=["surveillance"],
                   responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse},
                              503: {"model": ErrorResponse}})


@router.get("/summary", response_model=SummaryResponse)
def summary(request: Request, query: Annotated[SurveillanceQuery, Query()],
            service: SurveillanceService = Depends(get_surveillance_service)):
    """Selected-day patient counts, previous day, period unique patients and lab-item context.

    Omit dates for full manifest coverage; selected_date defaults to end_date. All dates
    are inclusive in Asia/Taipei. count is null on incomplete coverage; observed_count is
    evidence only. Lab coverage uses separate simulated audit events known at as_of.
    """
    return service.summary(query, request.state.request_id)


@router.get("/trends", response_model=TrendsResponse)
def trends(request: Request, query: Annotated[SurveillanceQuery, Query()],
           service: SurveillanceService = Depends(get_surveillance_service)):
    """Daily distinct patients by visit or collection date; optional seven-day averages.

    Repeat symptom=fever&symptom=cough to select symptom series. The total symptomatic
    union and ILI definition are unchanged by selection. Averages require seven complete
    calendar days, with lookback before the visible range, and include true zero days.
    """
    return service.trends(query, request.state.request_id)


@router.get("/symptoms", response_model=SymptomsResponse)
def symptoms(request: Request, query: Annotated[SurveillanceQuery, Query()],
             service: SurveillanceService = Depends(get_surveillance_service)):
    """Selected-day symptom distribution, comparisons, total symptomatic and ILI patients.

    Uses the same aggregation pipeline as summary and trends; no NLP requests are counted.
    rolling_window is accepted for a shared query contract but affects only /trends.
    """
    return service.symptoms(query, request.state.request_id)


@router.get("/outcomes", response_model=OutcomesResponse)
def outcomes(request: Request, query: Annotated[OutcomesQuery, Query()],
             service: SurveillanceOutcomesService = Depends(get_surveillance_outcomes_service)):
    """Experimental explicit linked cohort, 168-hour follow-up and exclusive outcomes.

    selection is required. Includes unknown follow-up and linkage exclusions in accounting.
    Untested is unavailable without a complete order inventory. See response definitions.
    """
    return service.outcomes(query, request.state.request_id)
