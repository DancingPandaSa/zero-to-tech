from fastapi import APIRouter, Depends, Request

from dependencies import get_analysis_service
from schemas.common import ErrorResponse
from schemas.symptoms import AnalyzeRequest, AnalyzeResponse
from services.analysis_service import AnalysisService

router = APIRouter(prefix="/api/symptoms", tags=["symptoms"])


@router.post("/analyze", response_model=AnalyzeResponse,
             responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
def analyze(body: AnalyzeRequest, request: Request,
            service: AnalysisService = Depends(get_analysis_service)) -> AnalyzeResponse:
    """Read symptoms from free text and answers. Educational use only; not a diagnosis."""
    return service.analyze(body, request.state.request_id)
