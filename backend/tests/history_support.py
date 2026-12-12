"""Synthetic test data for the analysis-history database tests. No real person or real health record.

Every message starts with SYNTHETIC_MARKER, and test_history_repository checks that, so a real-looking
sentence cannot slip in unnoticed. Token hashes are hashes of obviously fake tokens.
"""

import hashlib
import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from repositories.history_repository import NewRecord

SYNTHETIC_MARKER = "Synthetic example:"
SYNTHETIC_MESSAGES = (
    f"{SYNTHETIC_MARKER} fever and cough for three days.",
    f"{SYNTHETIC_MARKER} sore throat, no fever.",
    f"{SYNTHETIC_MARKER} headache since yesterday.",
)

T0 = datetime(2030, 1, 1, 9, 0, tzinfo=timezone.utc)    # fixed clock, far from today
DAY = timedelta(days=1)


def token_hash(name: str) -> str:
    """SHA-256 of a fake token, the same shape as a real stored hash."""
    return hashlib.sha256(f"synthetic-token-{name}".encode()).hexdigest()


def new_key(number: int) -> str:
    """A deterministic, valid idempotency key."""
    return str(uuid.UUID(int=number))


def synthetic_record(number: int = 1, created_at: datetime = T0, retention: timedelta = 30 * DAY,
                     message: str | None = None, **changes) -> NewRecord:
    assert message is None or message.startswith(SYNTHETIC_MARKER), "test messages must be marked synthetic"
    record = NewRecord(
        idempotency_key=new_key(number),
        created_at=created_at,
        expires_at=created_at + retention,
        result_schema_version=1,
        extractor_rules_version="v4",
        knowledge_schema_version="synthetic-1",
        knowledge_reviewed_at="2030-01-01",
        model_status="no_validated_model",
        model_version=None,
        app_release="test",
        triage_level="none",
        present_symptoms=("cough", "fever"),
        result={
            "symptoms": {
                "fever": {"status": "present", "source": "text", "label": None,
                          "experiencer": "self", "temporality": "current"},
                "cough": {"status": "present", "source": "answer", "label": None,
                          "experiencer": None, "temporality": None},
            },
            "duration_days": 3,
            "measured_temp_c": None,
            "triage": {"level": "none", "matched_sign_ids": []},
            "input_notice_shown": False,
        },
        request_fingerprint=hashlib.sha256(f"synthetic-request-{number}-{message}".encode()).hexdigest(),
        message_text=message,
    )
    return replace(record, **changes) if changes else record
