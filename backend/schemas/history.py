"""Request / response contracts for /api/history (design section 4). Every model forbids unknown fields.

The analysis input is the existing AnalyzeRequest, imported and not changed. `displayed` is only compared with the
server's recomputed result and is never stored (design section 7.13).
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool
from pydantic.types import UUID4

from schemas.symptoms import MAX_DURATION_DAYS, AnalyzeRequest, SymptomId, SymptomStatus

HistoryStatus = Literal["enabled", "disabled", "unavailable"]
TriageLevel = Literal["none", "emergency"]
ModelStatus = Literal["no_validated_model", "insufficient_data", "ok"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DisplayedResult(_Strict):
    """What the browser showed, for the RESULT_CHANGED comparison."""
    symptom_statuses: dict[SymptomId, SymptomStatus]
    triage_level: TriageLevel
    duration_days: int | None = Field(None, ge=0, le=MAX_DURATION_DAYS)
    measured_temp_c: float | None = Field(None, ge=30, le=45)
    model_status: ModelStatus


class SaveHistoryRequest(_Strict):
    analysis: AnalyzeRequest
    consent: StrictBool                       # must be the JSON value true; "true", 1 and false are refused
    save_message: StrictBool = False          # the separate, unchecked-by-default text consent
    idempotency_key: UUID4
    displayed: DisplayedResult


class SessionInfo(_Strict):
    status: HistoryStatus
    active: bool
    csrf_token: str | None = None
    retention_days: int | None = None
    deletion_days: int | None = None        # deleted or expired analyses leave all service storage within this
    session_expires_at: str | None = None
    record_count: int = 0
    max_records: int | None = None


class HistoryVersions(_Strict):
    result_schema: int
    extractor_rules: str
    knowledge_schema: str
    knowledge_reviewed_at: str
    model_status: str
    model_version: str | None
    app_release: str | None


class HistorySummary(_Strict):
    id: str
    created_at: str
    expires_at: str
    triage_level: TriageLevel
    present_symptoms: list[str]
    has_message: bool


class HistoryRecord(HistorySummary):
    message: str | None
    versions: HistoryVersions
    result: dict


class HistoryList(_Strict):
    items: list[HistorySummary]
    total: int
    retention_days: int


class SaveResult(_Strict):
    record: HistoryRecord
    csrf_token: str
    replayed: bool


# Field names that may appear in a validation error for /api/history. Anything else, such as a dictionary key
# chosen by the client, is cut from the reported path so it can never echo free text (design section 7.12).
SAFE_FIELD_NAMES = frozenset(
    set(SaveHistoryRequest.model_fields) | set(DisplayedResult.model_fields) | set(AnalyzeRequest.model_fields)
    | {"duration_days", "measured_temp_c", "age_60_plus", "sex", "contact_with_confirmed", "limit"}
    | set(SymptomId.__args__)
)
