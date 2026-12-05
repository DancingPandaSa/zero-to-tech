"""Attach a request ID to every request and response, for tracing across logs."""

import re
import uuid

from fastapi import Request

REQUEST_ID_HEADER = "X-Request-ID"
# Accept a client-supplied ID only if it is short and plain, so it cannot inject text into logs.
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def resolve_request_id(candidate: str | None) -> str:
    return candidate if candidate and _SAFE_REQUEST_ID.match(candidate) else uuid.uuid4().hex


async def request_id_middleware(request: Request, call_next):
    request.state.request_id = resolve_request_id(request.headers.get(REQUEST_ID_HEADER))
    response = await call_next(request)
    response.headers[REQUEST_ID_HEADER] = request.state.request_id
    return response
