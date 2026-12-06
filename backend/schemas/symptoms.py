"""Request / response contract for POST /api/symptoms/analyze."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.common import LOCALE_DEPRECATION, Locale, SourceRef

MAX_MESSAGE_LENGTH = 1000
MAX_DURATION_DAYS = 365

SymptomId = Literal[
    "fever", "cough", "sore_throat", "fatigue", "runny_nose", "muscle_pain", "headache",
    "shortness_of_breath", "trouble_breathing", "chest_pain", "abdominal_pain", "confusion",
    "dizziness", "hard_to_wake", "bluish_lips", "seizure", "not_urinating", "severe_muscle_pain",
    "severe_weakness", "symptoms_return",
]
SymptomStatus = Literal["present", "absent", "uncertain", "unknown"]
AnswerValue = Literal["yes", "no", "not_sure"]
PredictionTarget = Literal["covid_19", "influenza_a", "influenza_b"]


class AnalyzeContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duration_days: int | None = Field(None, ge=0, le=MAX_DURATION_DAYS)
    measured_temp_c: float | None = Field(None, ge=30, le=45)
    age_60_plus: bool | None = None
    sex: Literal["male", "female"] | None = None
    contact_with_confirmed: bool | None = None


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field("", max_length=MAX_MESSAGE_LENGTH)
    locale: Locale = Field("en", deprecated=True, description=LOCALE_DEPRECATION)
    answers: dict[SymptomId, AnswerValue] = {}
    context: AnalyzeContext = AnalyzeContext()
    include_research_mode: bool = False


class SymptomFinding(BaseModel):
    status: SymptomStatus
    source: Literal["text", "answer"] | None = None
    evidence: str | None = None
    label: str | None = None  # set for red flags, from the knowledge file
    # Read from the text only (v3); null for answers and unknown symptoms. Added fields, so older
    # clients that ignore them keep working. Triage does not use them yet (see annotation-guidelines §2).
    experiencer: Literal["self", "family", "other"] | None = None
    temporality: Literal["current", "past", "resolved"] | None = None


class FollowUpQuestion(BaseModel):
    id: str                                    # a SymptomId, or "duration_days"
    kind: Literal["yes_no_unsure", "number"]
    text: str
    options: list[AnswerValue] = []
    reason: Literal["red_flag", "core_symptom", "duration"]


class PredictionResult(BaseModel):
    value: float | None = None                 # null means "no result", never "zero"
    status: Literal["not_available", "insufficient_data", "ok"]
    reason: str | None = None
    model_id: str | None = None
    missing_features: list[str] = []


class TriageSign(BaseModel):
    id: str
    label: str
    source_wording: list[str]                  # verbatim wording on the source pages


class Triage(BaseModel):
    level: Literal["none", "emergency"]
    message: str | None = None
    matched_signs: list[TriageSign] = []
    general_advice: str                        # always shown, even when level is "none"
    sources: list[SourceRef] = []


class DiagnosticTestInfo(BaseModel):
    id: str
    icon: str
    title: str
    purpose: str
    timing: str
    limitations: str
    source_wording: list[str]
    sources: list[SourceRef]


class PreventionTip(BaseModel):
    id: str
    icon: str
    title: str
    text: str
    source_wording: list[str]
    sources: list[SourceRef]


class DiagnosticTestListResponse(BaseModel):
    items: list[DiagnosticTestInfo]
    reviewed_at: str
    translation_note: str


class PreventionListResponse(BaseModel):
    items: list[PreventionTip]
    reviewed_at: str
    translation_note: str


class AnalyzeResponse(BaseModel):
    request_id: str
    symptoms: dict[str, SymptomFinding]
    duration_days: int | None
    measured_temp_c: float | None
    follow_up_questions: list[FollowUpQuestion]
    predictions: dict[PredictionTarget, PredictionResult]
    research_mode: dict | None = None          # Phase 3
    test_information: list[DiagnosticTestInfo]
    prevention_information: list[PreventionTip]
    triage: Triage
    model_status: Literal["no_validated_model", "insufficient_data", "ok"]
    model_version: str | None = None
    limitations: list[str]
    sources: list[SourceRef]
    disclaimer: str
    # Added in v4 (optional, so older clients are unaffected): set when part of the message is not
    # English and therefore was not read. Never a statement about the user's health.
    input_notice: str | None = None
