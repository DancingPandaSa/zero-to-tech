"""Germ Detective analysis history: the rules behind the six /api/history endpoints (design sections 4 and 7).

Input : plain values from the router (cookie value, Origin, X-CSRF-Token, client address, validated request
        models), the current time, and the services it is built with.
Process: origin and CSRF checks, rate limits, strict consent, re-running the existing AnalysisService (called,
         not changed), the FOLLOW_UP_PENDING and RESULT_CHANGED rules, building the stored result from an explicit
         allowlist, idempotent session-scoped storage, sliding expiry and revocation.
Output : response models plus a CookieAction for the router to apply. Failures are ApiError with stable codes.

Logging: outcomes and counts only. Never the message, a token, a token hash, a CSRF token or a client address.
"""

import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from config import HistorySettings
from errors import ApiError
from repositories.history_repository import (
    HistoryRepository, NewRecord, RecordRow, SaveOutcome, to_db_time,
)
from repositories.knowledge_repository import MedicalKnowledge
from schemas.history import (
    HistoryList, HistoryRecord, HistorySummary, HistoryVersions, SaveHistoryRequest, SaveResult, SessionInfo,
)
from schemas.symptoms import AnalyzeResponse
from services.analysis_service import AnalysisService
from services.rate_limit import SlidingWindowLimiter
from services.session_service import ActiveSession, SessionLimitReached, SessionService
from services.symptom_extractor import RULES_VERSION

logger = logging.getLogger("germ_lab.history")

RESULT_SCHEMA_VERSION = 1
FINGERPRINT_CONTEXT = b"idem:v1:"
# The stored result is BUILT from these names only (an allowlist), never copied from the response and filtered.
STORED_FINDING_FIELDS = ("status", "source", "label", "experiencer", "temporality")


@dataclass(frozen=True)
class CookieAction:
    """What the router must do with the session cookie on a successful response."""
    kind: str                      # "none" | "set" | "clear"
    token: str | None = None

    @classmethod
    def none(cls) -> "CookieAction":
        return cls("none")

    @classmethod
    def clear(cls) -> "CookieAction":
        return cls("clear")


def stored_result(response: AnalyzeResponse) -> dict:
    """The structured result that is persisted: built field by field from an explicit allowlist."""
    return {
        "symptoms": {symptom_id: {name: getattr(finding, name) for name in STORED_FINDING_FIELDS}
                     for symptom_id, finding in sorted(response.symptoms.items())},
        "duration_days": response.duration_days,
        "measured_temp_c": response.measured_temp_c,
        "triage": {"level": response.triage.level,
                   "matched_sign_ids": [sign.id for sign in response.triage.matched_signs]},
        "input_notice_shown": response.input_notice is not None,
    }


def displayed_summary(response: AnalyzeResponse) -> dict:
    """The same shape as DisplayedResult, from the server's own result (RESULT_CHANGED comparison)."""
    return {
        "symptom_statuses": {symptom_id: finding.status for symptom_id, finding in response.symptoms.items()},
        "triage_level": response.triage.level,
        "duration_days": response.duration_days,
        "measured_temp_c": response.measured_temp_c,
        "model_status": response.model_status,
    }


def _summary(record: RecordRow) -> HistorySummary:
    return HistorySummary(id=record.id, created_at=to_db_time(record.created_at), expires_at=to_db_time(record.expires_at),
                          triage_level=record.triage_level, present_symptoms=list(record.present_symptoms),
                          has_message=record.message_text is not None)


def _detail(record: RecordRow) -> HistoryRecord:
    return HistoryRecord(
        **_summary(record).model_dump(), message=record.message_text, result=record.result,
        versions=HistoryVersions(
            result_schema=record.result_schema_version, extractor_rules=record.extractor_rules_version,
            knowledge_schema=record.knowledge_schema_version, knowledge_reviewed_at=record.knowledge_reviewed_at,
            model_status=record.model_status, model_version=record.model_version, app_release=record.app_release))


class HistoryService:
    def __init__(self, repository: HistoryRepository, sessions: SessionService, analysis: AnalysisService,
                 knowledge: MedicalKnowledge, settings: HistorySettings, secret: bytes,
                 save_limiter: SlidingWindowLimiter, session_limiter: SlidingWindowLimiter):
        self._repository = repository
        self._sessions = sessions
        self._analysis = analysis
        self._knowledge = knowledge
        self._settings = settings
        self._secret = secret
        self._save_limiter = save_limiter
        self._session_limiter = session_limiter

    # ----- shared checks -----

    def _require_origin(self, origin: str | None) -> None:
        if not self._sessions.origin_valid(origin):
            raise ApiError(403, "ORIGIN_NOT_ALLOWED", "This request did not come from an allowed page.")

    def _require_csrf(self, session: ActiveSession, csrf: str | None) -> None:
        if not self._sessions.csrf_valid(session, csrf):
            raise ApiError(403, "CSRF_FAILED", "The security token is missing or out of date. Reload and try again.")

    @staticmethod
    def _rate_limit(limiter: SlidingWindowLimiter, client: str, now: datetime) -> None:
        allowed, retry_after = limiter.allow(client, now)
        if not allowed:
            raise ApiError(429, "RATE_LIMITED", "Too many requests. Please wait and try again.",
                           headers={"Retry-After": str(retry_after)})

    def _resolve(self, cookie: str | None, now: datetime) -> tuple[ActiveSession | None, CookieAction]:
        """The session, and CLEAR when a cookie was sent that no longer works (unknown, expired, revoked)."""
        session = self._sessions.resolve(cookie, now)
        return session, CookieAction.clear() if cookie and session is None else CookieAction.none()

    def _renew(self, session: ActiveSession, now: datetime, token_cookie: str) -> CookieAction:
        """Sliding expiry: re-send the cookie only when the server-side expiry actually moved."""
        return CookieAction("set", token_cookie) if self._sessions.touch(session, now) else CookieAction.none()

    def _fingerprint(self, body: SaveHistoryRequest) -> str:
        canonical = json.dumps({"analysis": body.analysis.model_dump(mode="json"), "save_message": body.save_message},
                               sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        # Keyed (HMAC), not a plain hash: a plain SHA-256 of a short symptom sentence could be guessed back.
        return hmac.new(self._secret, FINGERPRINT_CONTEXT + canonical.encode("utf-8"), hashlib.sha256).hexdigest()

    # ----- endpoints -----

    def session_info(self, cookie: str | None, now: datetime) -> tuple[SessionInfo, CookieAction]:
        session, action = self._resolve(cookie, now)
        common = {"status": "enabled", "retention_days": self._settings.retention_days,
                  "deletion_days": self._settings.deletion_days, "max_records": self._settings.max_records_per_session}
        if session is None:
            return SessionInfo(active=False, **common), action
        renewed = self._renew(session, now, cookie)
        current = self._sessions.resolve(cookie, now) or session
        return SessionInfo(active=True, csrf_token=self._sessions.csrf_token(session),
                           session_expires_at=to_db_time(current.row.expires_at),
                           record_count=self._repository.count_records(session.row.id, now), **common), renewed

    def save(self, *, cookie: str | None, origin: str | None, csrf: str | None, client: str,
             body: SaveHistoryRequest, request_id: str, now: datetime) -> tuple[int, SaveResult, CookieAction]:
        self._require_origin(origin)
        session, _ = self._resolve(cookie, now)
        if session is not None:
            self._require_csrf(session, csrf)
        # First save (no valid session): there is no CSRF token yet. It is protected by the Origin allowlist above,
        # by the CORS preflight that a cross-site JSON request needs, and by SameSite=Lax (design section 7.4).
        self._rate_limit(self._save_limiter, client, now)
        if body.consent is not True:
            raise ApiError(422, "CONSENT_REQUIRED", "Saving needs your explicit consent.")

        response = self._analysis.analyze(body.analysis, request_id)    # existing service, unchanged
        if response.follow_up_questions:
            raise ApiError(409, "FOLLOW_UP_PENDING", "Answer the follow-up questions before saving this analysis.")
        if body.displayed.model_dump() != displayed_summary(response):
            raise ApiError(409, "RESULT_CHANGED",
                           "This analysis has changed since it was shown. Analyse again, review the result, then save.")

        new_token = None
        if session is None:
            self._rate_limit(self._session_limiter, client, now)
            try:
                started = self._sessions.start(now)
            except SessionLimitReached:
                raise ApiError(503, "HISTORY_CAPACITY_REACHED", "History cannot accept new visitors right now.") from None
            session, new_token = started.session, started.token

        stored = stored_result(response)
        record = NewRecord(
            idempotency_key=str(body.idempotency_key), created_at=now,
            expires_at=now + timedelta(days=self._settings.retention_days),
            result_schema_version=RESULT_SCHEMA_VERSION, extractor_rules_version=RULES_VERSION,
            knowledge_schema_version=self._knowledge.schema_version, knowledge_reviewed_at=self._knowledge.reviewed_at,
            model_status=response.model_status, model_version=response.model_version, app_release=self._settings.release,
            triage_level=response.triage.level,
            present_symptoms=tuple(sorted(k for k, finding in response.symptoms.items() if finding.status == "present")),
            result=stored, request_fingerprint=self._fingerprint(body),
            message_text=(body.analysis.message or None) if body.save_message else None,
        )
        outcome = self._repository.save_record(session.row.id, record, now, self._settings.max_records_per_session)
        logger.info("stage=history_save status=%s new_session=%s", outcome.outcome.value, new_token is not None)

        if outcome.outcome is SaveOutcome.KEY_CONFLICT:
            raise ApiError(409, "IDEMPOTENCY_KEY_REUSED",
                           "This save request was already used with different content. Analyse again to save.")
        if outcome.outcome is SaveOutcome.LIMIT_REACHED:
            raise ApiError(409, "HISTORY_LIMIT_REACHED", "Your history is full. Delete some saved analyses first.")
        if outcome.outcome is SaveOutcome.SESSION_NOT_ACTIVE:
            raise ApiError(409, "HISTORY_SESSION_ENDED", "Your history session ended. Please save again.")

        if new_token:
            action = CookieAction("set", new_token)
        else:
            renewed = self._renew(session, now, cookie)
            # A new record must stay reachable until it expires, so the cookie is re-sent with its full lifetime
            # (Max-Age = SESSION_TTL_DAYS, at least the retention). The session itself was extended by save_record.
            action = CookieAction("set", cookie) if outcome.outcome is SaveOutcome.CREATED else renewed
        result = SaveResult(record=_detail(outcome.record), csrf_token=self._sessions.csrf_token(session),
                            replayed=outcome.outcome is SaveOutcome.REPLAYED)
        return (201 if outcome.outcome is SaveOutcome.CREATED else 200), result, action

    def list_history(self, cookie: str | None, limit: int, now: datetime) -> tuple[HistoryList, CookieAction]:
        session, action = self._resolve(cookie, now)
        if session is None:
            return HistoryList(items=[], total=0, retention_days=self._settings.retention_days), action
        records = self._repository.list_records(session.row.id, now, limit)
        return (HistoryList(items=[_summary(r) for r in records], total=self._repository.count_records(session.row.id, now),
                            retention_days=self._settings.retention_days), self._renew(session, now, cookie))

    def get(self, cookie: str | None, record_id: str, now: datetime) -> tuple[HistoryRecord, CookieAction]:
        session, _ = self._resolve(cookie, now)
        record = self._repository.get_record(session.row.id, record_id, now) if session else None
        if record is None:   # missing, expired, malformed and another session's record all look the same
            raise ApiError(404, "HISTORY_NOT_FOUND", "This saved analysis was not found.")
        return _detail(record), self._renew(session, now, cookie)

    def delete(self, *, cookie: str | None, origin: str | None, csrf: str | None, record_id: str, now: datetime) -> None:
        self._require_origin(origin)
        session, _ = self._resolve(cookie, now)
        if session is None:
            raise ApiError(404, "HISTORY_NOT_FOUND", "This saved analysis was not found.")
        self._require_csrf(session, csrf)
        purge_after = now + timedelta(days=self._settings.backup_retention_days + 1)
        if not self._repository.delete_record(session.row.id, record_id, now, purge_after):
            raise ApiError(404, "HISTORY_NOT_FOUND", "This saved analysis was not found.")
        logger.info("stage=history_delete status=ok")

    def clear(self, *, cookie: str | None, origin: str | None, csrf: str | None, now: datetime) -> None:
        """Delete every record AND the session, and record the revocation. Always clears the cookie."""
        self._require_origin(origin)
        session, _ = self._resolve(cookie, now)
        if session is None:
            return                                  # nothing to delete; the router still clears the cookie
        self._require_csrf(session, csrf)
        self._sessions.revoke(session, now)
