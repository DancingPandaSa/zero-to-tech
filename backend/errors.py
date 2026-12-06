"""Error responses.

New endpoints under /api/symptoms, /api/knowledge, /api/research and /api/surveillance use the {"error": {...}} format. Existing
endpoints keep FastAPI's default format so their contract does not change.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from middleware import REQUEST_ID_HEADER, resolve_request_id
from schemas.common import ErrorBody, ErrorResponse, FieldError

logger = logging.getLogger("germ_detective.errors")

NEW_ERROR_FORMAT_PREFIXES = ("/api/symptoms", "/api/knowledge", "/api/research", "/api/surveillance")


class ApiError(Exception):
    """An expected failure with a stable code, e.g. optional research results that were never generated."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or resolve_request_id(None)


def _stage(request: Request) -> str:
    return request.url.path.strip("/").replace("/", ".")


def _error_response(status: int, body: ErrorBody) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErrorResponse(error=body).model_dump(),
                        headers={REQUEST_ID_HEADER: body.request_id})


async def validation_error_handler(request: Request, exc: RequestValidationError):
    if not request.url.path.startswith(NEW_ERROR_FORMAT_PREFIXES):
        return await request_validation_exception_handler(request, exc)
    fields = [FieldError(field=".".join(str(part) for part in error["loc"][1:]) or "body",
                         message=error["msg"]) for error in exc.errors()]
    body = ErrorBody(code="INVALID_REQUEST", message="The request did not pass validation.",
                     stage=_stage(request), request_id=_request_id(request), fields=fields)
    logger.warning("stage=%s status=rejected request_id=%s fields=%s",
                   body.stage, body.request_id, [field.field for field in fields])
    return _error_response(422, body)


async def api_error_handler(request: Request, exc: ApiError):
    body = ErrorBody(code=exc.code, message=exc.message, stage=_stage(request), request_id=_request_id(request))
    logger.warning("stage=%s status=%s code=%s request_id=%s", body.stage, exc.status, exc.code, body.request_id)
    return _error_response(exc.status, body)


async def unexpected_error_handler(request: Request, exc: Exception):
    body = ErrorBody(code="INTERNAL_ERROR", message="Something went wrong on the server.",
                     stage=_stage(request), request_id=_request_id(request))
    logger.exception("stage=%s status=failed request_id=%s", body.stage, body.request_id)
    return _error_response(500, body)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
