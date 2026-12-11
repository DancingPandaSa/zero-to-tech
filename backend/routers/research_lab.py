"""Read-only precomputed Research Lab endpoints; existing research API is preserved."""
from typing import Annotated, Literal
from fastapi import APIRouter, Query, Request
from schemas.research_lab import LabQuery, LabResponse
from services.research_lab_service import response

router=APIRouter(prefix='/api/research/lab',tags=['research-lab'])


@router.get('/{section}',response_model=LabResponse)
def research_lab(section:Literal['catalog','explorer','baseline','time-machine','anomaly'],
                 request:Request, query:Annotated[LabQuery,Query()]):
    """Versioned artifact selections only. No fitting, dynamic execution or filesystem input.

    See catalog for valid identifiers. Availability date selects observed first-positive
    message evidence only. Metadata documents units, limitations and SHA-256 provenance.
    """
    return response(section,query,request.state.request_id)
