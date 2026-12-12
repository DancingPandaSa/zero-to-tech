"""App assembly only: middleware, error handlers and routers. No business logic here."""

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import cors_origins
from dependencies import get_analysis_service
from errors import register_exception_handlers
from middleware import REQUEST_ID_HEADER, HistoryRequestGuard, request_id_middleware
from routers import chat, history, infections, knowledge, research, research_lab, surveillance, symptoms
from services.history_runtime import purge_periodically, start_history

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_analysis_service()  # load and validate data files now, so bad data stops startup
    # Analysis history: off unless HISTORY_ENABLED=true. A failure here only makes history "unavailable";
    # it never stops start-up or affects another endpoint (docs/germ-detective/history-design.md, 7.9).
    app.state.history = start_history()
    purge = asyncio.create_task(purge_periodically(app.state.history)) if app.state.history.enabled else None
    yield
    if purge is not None:
        purge.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await purge


app = FastAPI(lifespan=lifespan)

# Innermost: limit /api/history bodies before parsing and mark history responses no-store.
app.add_middleware(HistoryRequestGuard)
# Allow the frontend origin(s) from config to call the API. Credentials (cookies) are needed only by
# /api/history; they work because the origins are an exact list, never "*". DELETE is used by history only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
    expose_headers=[REQUEST_ID_HEADER],
)
app.middleware("http")(request_id_middleware)
register_exception_handlers(app)

app.include_router(infections.router)
app.include_router(chat.router)
app.include_router(symptoms.router)
app.include_router(knowledge.router)
app.include_router(research.router)
app.include_router(research_lab.router)
app.include_router(surveillance.router)
app.include_router(history.router)


@app.get("/")
def root():
    return {
        "message": "Hospital Infection API is running"
    }
