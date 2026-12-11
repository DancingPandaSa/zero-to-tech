"""Settings read from environment variables."""

import os

DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://localhost:3005"


def cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
