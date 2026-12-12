"""HTTP layer for Germ Detective analysis history: the six endpoints of design section 4.

The only place that reads the session cookie, the Origin and X-CSRF-Token headers and the client address, and the
only place that sets or deletes the cookie. All rules live in services/history_service.py.

Client address: request.client.host as uvicorn reports it. X-Forwarded-For is never read here; uvicorn applies it
only for proxies listed in --forwarded-allow-ips (design section 7.11).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Path, Query, Request, Response
from fastapi.responses import JSONResponse

from dependencies import get_history_runtime, get_history_service
from errors import ApiError
from schemas.common import ErrorResponse
from schemas.history import HistoryList, HistoryRecord, SaveHistoryRequest, SaveResult, SessionInfo
from services.history_runtime import HistoryRuntime
from services.history_service import CookieAction, HistoryService
from services.session_service import COOKIE_NAME, CookiePolicy

router = APIRouter(prefix="/api/history", tags=["history"],
                   responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse},
                              409: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
                              422: {"model": ErrorResponse}, 429: {"model": ErrorResponse},
                              503: {"model": ErrorResponse}})

Origin = Annotated[str | None, Header(include_in_schema=False)]
CsrfToken = Annotated[str | None, Header(alias="X-CSRF-Token")]
# No pattern here on purpose: a malformed id must look exactly like a missing one (404), not a validation error.
RecordId = Annotated[str, Path(max_length=64, description="A saved analysis id (22 characters).")]


def _apply(response: Response, action: CookieAction, runtime: HistoryRuntime) -> Response:
    """Set or delete the cookie with ONE policy, so creation, renewal and deletion always match."""
    policy = CookiePolicy.from_settings(runtime.settings)
    if action.kind == "set":
        response.set_cookie(**policy.set_attributes(action.token))
    elif action.kind == "clear":
        response.delete_cookie(**policy.clear_attributes())
    return response


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/session", response_model=SessionInfo)
def session(request: Request, runtime: Annotated[HistoryRuntime, Depends(get_history_runtime)]):
    """History status for this browser, and the CSRF token when a session is active. Never creates a session."""
    if not runtime.enabled:
        return JSONResponse(SessionInfo(status=runtime.status, active=False).model_dump())
    scope = get_history_service(request)          # the same per-request connection as Depends would give
    try:
        service = next(scope)
    except ApiError:
        return JSONResponse(SessionInfo(status="unavailable", active=False).model_dump())
    try:
        info, action = service.session_info(request.cookies.get(COOKIE_NAME), runtime.clock())
        return _apply(JSONResponse(info.model_dump()), action, runtime)
    finally:
        scope.close()                              # closes the database connection


@router.post("", response_model=SaveResult, status_code=201)
def save(body: SaveHistoryRequest, request: Request, origin: Origin = None, x_csrf_token: CsrfToken = None,
         service: HistoryService = Depends(get_history_service),
         runtime: HistoryRuntime = Depends(get_history_runtime)):
    """Save a completed analysis after explicit consent. The server re-runs the analysis and stores its own result.
    201 for a new record, 200 when the same request (same idempotency key and content) was saved before."""
    status, result, action = service.save(
        cookie=request.cookies.get(COOKIE_NAME), origin=origin, csrf=x_csrf_token, client=_client(request),
        body=body, request_id=request.state.request_id, now=runtime.clock())
    return _apply(JSONResponse(result.model_dump(), status_code=status), action, runtime)


@router.get("", response_model=HistoryList)
def list_history(request: Request, limit: Annotated[int, Query(ge=1, le=100)] = 20,
                 service: HistoryService = Depends(get_history_service),
                 runtime: HistoryRuntime = Depends(get_history_runtime)):
    """This browser's saved analyses, newest first. Without a session: an empty list."""
    result, action = service.list_history(request.cookies.get(COOKIE_NAME), limit, runtime.clock())
    return _apply(JSONResponse(result.model_dump()), action, runtime)


@router.get("/{record_id}", response_model=HistoryRecord)
def get_record(record_id: RecordId, request: Request, service: HistoryService = Depends(get_history_service),
               runtime: HistoryRuntime = Depends(get_history_runtime)):
    """One saved analysis of this browser. Another browser's record is 404, exactly like a missing one."""
    result, action = service.get(request.cookies.get(COOKIE_NAME), record_id, runtime.clock())
    return _apply(JSONResponse(result.model_dump()), action, runtime)


@router.delete("/{record_id}", status_code=204, response_class=Response)
def delete_record(record_id: RecordId, request: Request, origin: Origin = None, x_csrf_token: CsrfToken = None,
                  service: HistoryService = Depends(get_history_service),
                  runtime: HistoryRuntime = Depends(get_history_runtime)):
    service.delete(cookie=request.cookies.get(COOKIE_NAME), origin=origin, csrf=x_csrf_token,
                   record_id=record_id, now=runtime.clock())
    return Response(status_code=204)


@router.delete("", status_code=204, response_class=Response)
def clear_history(request: Request, origin: Origin = None, x_csrf_token: CsrfToken = None,
                  service: HistoryService = Depends(get_history_service),
                  runtime: HistoryRuntime = Depends(get_history_runtime)):
    """Delete all records and the session, record the revocation, and clear the cookie."""
    service.clear(cookie=request.cookies.get(COOKIE_NAME), origin=origin, csrf=x_csrf_token, now=runtime.clock())
    return _apply(Response(status_code=204), CookieAction.clear(), runtime)
