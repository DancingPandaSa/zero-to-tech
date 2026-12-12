"""Error responses.

New endpoints under /api/symptoms, /api/knowledge, /api/research, /api/surveillance and /api/history use the {"error": {...}} format. Existing
endpoints keep FastAPI's default format so their contract does not change.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from middleware import REQUEST_ID_HEADER, resolve_request_id
from schemas.common import ErrorBody, ErrorResponse, FieldError
from schemas.history import SAFE_FIELD_NAMES

logger = logging.getLogger("germ_detective.errors")

NEW_ERROR_FORMAT_PREFIXES = ("/api/symptoms", "/api/knowledge", "/api/research", "/api/surveillance", "/api/history")
HISTORY_PREFIX = "/api/history"


class ApiError(Exception):
    """An expected failure with a stable code, e.g. optional research results that were never generated."""

    def __init__(self, status: int, code: str, message: str, headers: dict[str, str] | None = None):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message
        self.headers = headers or {}


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or resolve_request_id(None)


def _stage(request: Request) -> str:
    path = request.url.path
    if path.startswith(HISTORY_PREFIX):
        # History paths carry caller-chosen record ids: name the route template, never echo or log the raw path.
        path = getattr(request.scope.get("route"), "path", HISTORY_PREFIX)
    return path.strip("/").replace("/", ".")


def _error_response(status: int, body: ErrorBody, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErrorResponse(error=body).model_dump(),
                        headers={**(headers or {}), REQUEST_ID_HEADER: body.request_id})


def _field_path(request: Request, location) -> str:
    parts = [str(part) for part in location[1:]]
    if request.url.path.startswith(HISTORY_PREFIX):
        # History: report only known field names. A dictionary key chosen by the client (for example a made-up
        # key in "answers") could contain free text, so the path stops before it (design section 7.12).
        safe = []
        for part in location[1:]:
            if isinstance(part, int) or part in SAFE_FIELD_NAMES:
                safe.append(str(part))
            else:
                break
        parts = safe
    return ".".join(parts) or "body"


async def validation_error_handler(request: Request, exc: RequestValidationError):
    if not request.url.path.startswith(NEW_ERROR_FORMAT_PREFIXES):
        return await request_validation_exception_handler(request, exc)
    fields = [FieldError(field=_field_path(request, error["loc"]), message=error["msg"]) for error in exc.errors()]
    body = ErrorBody(code="INVALID_REQUEST", message="The request did not pass validation.",
                     stage=_stage(request), request_id=_request_id(request), fields=fields)
    logger.warning("stage=%s status=rejected request_id=%s fields=%s",
                   body.stage, body.request_id, [field.field for field in fields])
    return _error_response(422, body)


async def api_error_handler(request: Request, exc: ApiError):
    body = ErrorBody(code=exc.code, message=exc.message, stage=_stage(request), request_id=_request_id(request))
    logger.warning("stage=%s status=%s code=%s request_id=%s", body.stage, exc.status, exc.code, body.request_id)
    return _error_response(exc.status, body, exc.headers)


async def unexpected_error_handler(request: Request, exc: Exception):
    body = ErrorBody(code="INTERNAL_ERROR", message="Something went wrong on the server.",
                     stage=_stage(request), request_id=_request_id(request))
    logger.exception("stage=%s status=failed request_id=%s", body.stage, body.request_id)
    return _error_response(500, body)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
