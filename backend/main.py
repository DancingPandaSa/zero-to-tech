"""App assembly only: middleware, error handlers and routers. No business logic here."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import cors_origins
from dependencies import get_analysis_service
from errors import register_exception_handlers
from middleware import REQUEST_ID_HEADER, request_id_middleware
from routers import chat, infections, knowledge, research, research_lab, surveillance, symptoms

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_analysis_service()  # load and validate data files now, so bad data stops startup
    yield


app = FastAPI(lifespan=lifespan)

# Allow the frontend origin(s) from config to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_methods=["GET", "POST"],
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


@app.get("/")
def root():
    return {
        "message": "Hospital Infection API is running"
    }
