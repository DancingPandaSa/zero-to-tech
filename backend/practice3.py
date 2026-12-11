
from fastapi import FastAPI
from pydantic import BaseModel
from services.symptom_extractor import extract
from fastapi.encoders import jsonable_encoder
from datetime import datetime, timezone
from practice_storage import get_history, save_record


app = FastAPI()


class AnalyzeRequest(BaseModel):
    text: str


@app.get("/")
def root():
    return {
        "message": "Practice API is running"
    }


# Helper function
def symptom_label(status):
    if status == "present":
        return "Detected"
    elif status == "absent":
        return "Reported absent"
    elif status == "uncertain":
        return "Uncertain"
    else:
        return "Unknown"


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    text = req.text
    result = extract(text)

    labels = {}

    for name, finding in result.findings.items():
        labels[name] = symptom_label(finding.status)

    record = {
        "text": text,
        "findings": result.findings,
        "labels": labels,
        "duration_days": result.duration_days,
        "measured_temp_c": result.measured_temp_c,
        "unsupported_text": result.unsupported_text,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")
    }

    record = jsonable_encoder(record)
    save_record(record)
    return record


@app.get("/api/history")
def history():
    return get_history()
