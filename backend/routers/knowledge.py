"""Sourced test and prevention information, browsable without analysing symptoms."""

from fastapi import APIRouter, Depends, Query

from dependencies import get_knowledge
from repositories.knowledge_repository import MedicalKnowledge
from schemas.common import LOCALE_DEPRECATION, ErrorResponse, Locale
from schemas.symptoms import DiagnosticTestListResponse, PreventionListResponse
from services import knowledge_service

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"], responses={422: {"model": ErrorResponse}})


@router.get("/tests", response_model=DiagnosticTestListResponse)
def tests(locale: Locale = Query("en", deprecated=True, description=LOCALE_DEPRECATION),
          knowledge: MedicalKnowledge = Depends(get_knowledge)):
    return DiagnosticTestListResponse(items=knowledge_service.list_tests(knowledge),
                                      reviewed_at=knowledge.reviewed_at,
                                      translation_note=knowledge.translation_note)


@router.get("/prevention", response_model=PreventionListResponse)
def prevention(locale: Locale = Query("en", deprecated=True, description=LOCALE_DEPRECATION),
               knowledge: MedicalKnowledge = Depends(get_knowledge)):
    return PreventionListResponse(items=knowledge_service.list_prevention(knowledge),
                                  reviewed_at=knowledge.reviewed_at,
                                  translation_note=knowledge.translation_note)
