"""Attach a request ID to every request and response, for tracing across logs; guard /api/history requests."""

import json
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


# ----- /api/history guard (Germ Detective analysis history, design sections 4.3 and 7.11) -----

HISTORY_PREFIX = "/api/history"
DEFAULT_HISTORY_MAX_BODY_BYTES = 16_384


def _is_history(path: str) -> bool:
    return path == HISTORY_PREFIX or path.startswith(HISTORY_PREFIX + "/")


class HistoryRequestGuard:
    """Pure ASGI middleware for /api/history only; every other path passes through untouched.

    * Request bodies are limited BEFORE FastAPI parses them: a too-large Content-Length is refused at once, and a
      streamed body is read only up to the limit (so a body without Content-Length cannot get around it).
    * Every history response, errors included, carries Cache-Control: no-store, so neither the browser nor a
      proxy keeps a copy of session or health-related data.
    The limit is read from app.state.history (set at start-up); before that, the default of 16 KiB applies.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not _is_history(scope["path"]):
            await self.app(scope, receive, send)
            return

        async def send_no_store(message):
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"cache-control"]
                message = {**message, "headers": headers + [(b"cache-control", b"no-store")]}
            await send(message)

        runtime = getattr(getattr(scope.get("app"), "state", None), "history", None)
        settings = getattr(runtime, "settings", None)
        limit = settings.max_body_bytes if settings is not None else DEFAULT_HISTORY_MAX_BODY_BYTES

        declared = dict(scope.get("headers", [])).get(b"content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > limit):
            await self._too_large(scope, send_no_store)
            return

        chunks, total, more = [], 0, True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body = message.get("body", b"")
            total += len(body)
            if total > limit:
                await self._too_large(scope, send_no_store)
                return
            chunks.append(body)
            more = message.get("more_body", False)

        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()

        await self.app(scope, replay, send_no_store)

    @staticmethod
    async def _too_large(scope, send):
        request_id = scope.get("state", {}).get("request_id") or uuid.uuid4().hex
        body = json.dumps({"error": {"code": "REQUEST_TOO_LARGE", "message": "The request is too large.",
                                     "stage": scope["path"].strip("/").replace("/", "."), "request_id": request_id,
                                     "fields": []}}).encode()
        await send({"type": "http.response.start", "status": 413,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
                                (REQUEST_ID_HEADER.lower().encode(), request_id.encode())]})
        await send({"type": "http.response.body", "body": body})
