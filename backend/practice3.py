
import uuid
import os

# MODIFIED: Environment configuration
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, Request, Response, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from datetime import datetime, timezone

from services.symptom_extractor import extract
from practice_storage import get_history, save_record, init_db


# ==========================================
# 1. Environment configuration
# ==========================================

# MODIFIED: Load backend/.env using an absolute path
load_dotenv(Path(__file__).resolve().parent / ".env")

# MODIFIED: Read allowed origins from environment
allow_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3005"
    ).split(",")
    if origin.strip()
]


# ==========================================
# 2. Initialize database and application
# ==========================================

init_db()

app = FastAPI()


# Request schema
class AnalyzeRequest(BaseModel):
    text: str


# ==========================================
# 3. CORS configuration
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Request-ID"],
)


# ==========================================
# 4. Session management
# ==========================================

def get_session_id(
    request: Request,
    response: Response
) -> str:

    # Check whether the browser already has a session ID
    sid = request.cookies.get("session_id")

    # Create a new session for a first-time visitor
    if not sid:
        sid = uuid.uuid4().hex

        response.set_cookie(
            key="session_id",
            value=sid,
            httponly=True,
            samesite="lax",
            max_age=60 * 60 * 24 * 30,
        )

    return sid


# ==========================================
# 5. Root endpoint
# ==========================================

@app.get("/")
def root():
    return {
        "message": "Practice API is running"
    }


# ==========================================
# 6. Symptom label conversion
# ==========================================

def symptom_label(status):

    if status == "present":
        return "Detected"

    elif status == "absent":
        return "Reported absent"

    elif status == "uncertain":
        return "Uncertain"

    else:
        return "Unknown"


# ==========================================
# 7. Analyze symptoms
# ==========================================

@app.post("/api/analyze")
def analyze(
    req: AnalyzeRequest,
    request: Request,
    response: Response
):

    # Get or create the visitor's session ID
    session_id = get_session_id(request, response)

    # Extract symptoms
    text = req.text
    result = extract(text)

    # Generate readable symptom labels
    labels = {}

    for name, finding in result.findings.items():
        labels[name] = symptom_label(finding.status)

    # Build the analysis record
    record = {
        "text": text,
        "findings": result.findings,
        "labels": labels,
        "duration_days": result.duration_days,
        "measured_temp_c": result.measured_temp_c,
        "unsupported_text": result.unsupported_text,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds")
    }

    # Convert to JSON-compatible data
    record = jsonable_encoder(record)

    # Save the analysis with its session ID
    save_record(session_id, record)

    return record


# ==========================================
# 8. Retrieve analysis history
# ==========================================

@app.get("/api/history")
def history(
    request: Request,
    response: Response,
    limit: int = Query(default=10, ge=1, le=100)
):

    # Get or create the visitor's session ID
    session_id = get_session_id(request, response)

    # Retrieve only the current session's records
    return get_history(session_id, limit)
