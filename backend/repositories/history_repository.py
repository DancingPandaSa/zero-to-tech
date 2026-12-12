"""Session-scoped data access for Germ Detective analysis history (SQL only, no business rules).

Input : an open connection from repositories.history_db, plus values already decided by the caller
        (token hashes, expiry times, limits). The clock is always passed in as `now`, so tests control time.
Process: every record query is filtered by session id, and by expiry time (logical expiry), so one session can
         never read another session's records and expired data is never returned even before it is purged.
Output : small frozen dataclasses; the raw token, the session's token hash and the idempotency key never leave.

Design: docs/germ-detective/history-design.md, sections 3 and 7. Phase 1: not used by any endpoint yet.
"""

import json
import re
import secrets
import sqlite3
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from repositories.history_db import transaction

TIME_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"     # fixed width, so text order is time order
TOKEN_HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
RECORD_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{22}$")
MAX_MESSAGE_LENGTH = 1000
# Defence in depth: whatever the service builds, these never reach the database (design section 3.3).
FORBIDDEN_RESULT_KEYS = frozenset({"evidence", "age_60_plus", "sex", "contact_with_confirmed"})
FINGERPRINT_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def to_db_time(moment: datetime) -> str:
    if moment.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


def from_db_time(text: str) -> datetime:
    return datetime.strptime(text, TIME_FORMAT).replace(tzinfo=timezone.utc)


def _require_token_hash(token_hash: str) -> None:
    if not isinstance(token_hash, str) or not TOKEN_HASH_PATTERN.match(token_hash):
        raise ValueError("token_hash must be 64 lowercase hex characters")


def _require_idempotency_key(key: str) -> None:
    try:
        valid = str(uuid.UUID(key)) == key
    except (ValueError, TypeError, AttributeError):
        valid = False
    if not valid:
        raise ValueError("idempotency_key must be a lowercase hyphenated UUID")


def _forbidden_keys(value: object) -> set[str]:
    if isinstance(value, Mapping):
        found = {key for key in value if key in FORBIDDEN_RESULT_KEYS}
        for item in value.values():
            found |= _forbidden_keys(item)
        return found
    if isinstance(value, (list, tuple)):
        found: set[str] = set()
        for item in value:
            found |= _forbidden_keys(item)
        return found
    return set()


def _encode(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


@dataclass(frozen=True)
class SessionRow:
    id: int
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime


@dataclass(frozen=True)
class NewRecord:
    idempotency_key: str
    created_at: datetime
    expires_at: datetime
    result_schema_version: int
    extractor_rules_version: str
    knowledge_schema_version: str
    knowledge_reviewed_at: str
    model_status: str
    model_version: str | None
    app_release: str | None
    triage_level: str
    present_symptoms: tuple[str, ...]
    result: Mapping[str, object]
    request_fingerprint: str
    message_text: str | None = None

    def validate(self) -> None:
        _require_idempotency_key(self.idempotency_key)
        if not isinstance(self.request_fingerprint, str) or not FINGERPRINT_PATTERN.match(self.request_fingerprint):
            raise ValueError("request_fingerprint must be 64 lowercase hex characters")
        if self.expires_at <= self.created_at:
            raise ValueError("expires_at must be after created_at")
        if self.message_text is not None and len(self.message_text) > MAX_MESSAGE_LENGTH:
            raise ValueError(f"message_text is longer than {MAX_MESSAGE_LENGTH} characters")
        forbidden = _forbidden_keys(self.result)
        if forbidden:
            raise ValueError(f"result contains fields that must not be stored: {sorted(forbidden)}")


@dataclass(frozen=True)
class RecordRow:
    id: str
    created_at: datetime
    expires_at: datetime
    result_schema_version: int
    extractor_rules_version: str
    knowledge_schema_version: str
    knowledge_reviewed_at: str
    model_status: str
    model_version: str | None
    app_release: str | None
    triage_level: str
    present_count: int
    present_symptoms: tuple[str, ...]
    result: dict
    message_text: str | None


class SaveOutcome(Enum):
    CREATED = "created"
    REPLAYED = "replayed"                  # same key and same content in the same session: the original record
    KEY_CONFLICT = "key_conflict"          # same key in the same session but different content: nothing changes
    LIMIT_REACHED = "limit_reached"
    SESSION_NOT_ACTIVE = "session_not_active"


@dataclass(frozen=True)
class SaveResult:
    outcome: SaveOutcome
    record: RecordRow | None


@dataclass(frozen=True)
class ReplayCounts:
    tombstones_copied: int
    records: int            # deleted one by one, or with a cleared session
    sessions: int


@dataclass(frozen=True)
class PurgeCounts:
    sessions: int
    records: int
    tombstones: int


_RECORD_COLUMNS = """id, created_at, expires_at, result_schema_version, extractor_rules_version,
    knowledge_schema_version, knowledge_reviewed_at, model_status, model_version, app_release,
    triage_level, present_count, present_symptoms, result_json, message_text"""


def _session(row: sqlite3.Row) -> SessionRow:
    return SessionRow(id=row["id"], created_at=from_db_time(row["created_at"]),
                      last_seen_at=from_db_time(row["last_seen_at"]), expires_at=from_db_time(row["expires_at"]))


def _record(row: sqlite3.Row) -> RecordRow:
    return RecordRow(
        id=row["id"], created_at=from_db_time(row["created_at"]), expires_at=from_db_time(row["expires_at"]),
        result_schema_version=row["result_schema_version"], extractor_rules_version=row["extractor_rules_version"],
        knowledge_schema_version=row["knowledge_schema_version"], knowledge_reviewed_at=row["knowledge_reviewed_at"],
        model_status=row["model_status"], model_version=row["model_version"], app_release=row["app_release"],
        triage_level=row["triage_level"], present_count=row["present_count"],
        present_symptoms=tuple(json.loads(row["present_symptoms"])), result=json.loads(row["result_json"]),
        message_text=row["message_text"],
    )


class HistoryRepository:
    def __init__(self, connection: sqlite3.Connection,
                 new_record_id: Callable[[], str] = lambda: secrets.token_urlsafe(16)):
        self._db = connection
        self._new_record_id = new_record_id

    # ----- sessions -----

    def create_session(self, token_hash: str, now: datetime, expires_at: datetime,
                       max_sessions: int | None = None) -> SessionRow | None:
        """Insert a session. Returns None when the number of active sessions has reached max_sessions."""
        _require_token_hash(token_hash)
        if expires_at <= now:
            raise ValueError("expires_at must be after now")
        stamp = to_db_time(now)
        with transaction(self._db):
            if max_sessions is not None:
                active = self._db.execute("SELECT count(*) FROM sessions WHERE expires_at > ?", (stamp,)).fetchone()[0]
                if active >= max_sessions:
                    return None
            cursor = self._db.execute(
                "INSERT INTO sessions (token_hash, created_at, last_seen_at, expires_at) VALUES (?, ?, ?, ?)",
                (token_hash, stamp, stamp, to_db_time(expires_at)))
            row = self._db.execute("SELECT * FROM sessions WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _session(row)

    def find_active_session(self, token_hash: str, now: datetime) -> SessionRow | None:
        """The session for this token hash, or None if unknown, revoked or expired."""
        if not isinstance(token_hash, str) or not TOKEN_HASH_PATTERN.match(token_hash):
            return None
        row = self._db.execute("SELECT * FROM sessions WHERE token_hash = ? AND expires_at > ?",
                               (token_hash, to_db_time(now))).fetchone()
        return _session(row) if row else None

    def extend_session(self, session_id: int, now: datetime, expires_at: datetime) -> bool:
        """Sliding expiry: record activity and move expires_at forward. Does nothing to an expired session."""
        if expires_at <= now:
            raise ValueError("expires_at must be after now")
        stamp = to_db_time(now)
        with transaction(self._db):
            cursor = self._db.execute(
                "UPDATE sessions SET last_seen_at = ?, expires_at = max(expires_at, ?) WHERE id = ? AND expires_at > ?",
                (stamp, to_db_time(expires_at), session_id, stamp))
        return cursor.rowcount == 1

    def revoke_session(self, session_id: int, now: datetime, tombstone_purge_after: datetime) -> bool:
        """Delete a session and, by cascade, all its records. A tombstone with the token hash lets a backup
        restore delete this session again (design section 7.7). Returns False if there was no such session."""
        with transaction(self._db):
            row = self._db.execute("SELECT token_hash FROM sessions WHERE id = ?", (session_id,)).fetchone()
            if row is None:
                return False
            self._add_tombstone("session", row["token_hash"], now, tombstone_purge_after)
            self._db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        return True

    def count_active_sessions(self, now: datetime) -> int:
        return self._db.execute("SELECT count(*) FROM sessions WHERE expires_at > ?", (to_db_time(now),)).fetchone()[0]

    # ----- records (every query is scoped by session_id) -----

    def save_record(self, session_id: int, record: NewRecord, now: datetime, max_records: int) -> SaveResult:
        """Insert a record once per (session, idempotency key), within the session's record limit.

        One IMMEDIATE transaction holds the write lock for the whole check-then-insert, so two identical
        requests cannot both insert. The UNIQUE constraint is the second guarantee.
        A new record also extends its session to at least the record's expiry, in the same transaction, so a
        session never ends before its newest record and the cascade never deletes a record early (section 7.5).
        """
        record.validate()
        if max_records < 1:
            raise ValueError("max_records must be at least 1")
        stamp = to_db_time(now)
        with transaction(self._db):
            active = self._db.execute("SELECT 1 FROM sessions WHERE id = ? AND expires_at > ?",
                                      (session_id, stamp)).fetchone()
            if active is None:
                return SaveResult(SaveOutcome.SESSION_NOT_ACTIVE, None)
            # Expired records of this session are removed first, so they neither count towards the limit
            # nor block their idempotency key.
            self._db.execute("DELETE FROM analysis_records WHERE session_id = ? AND expires_at <= ?",
                             (session_id, stamp))
            existing = self._db.execute(
                f"""SELECT {_RECORD_COLUMNS}, request_fingerprint FROM analysis_records
                    WHERE session_id = ? AND idempotency_key = ?""",
                (session_id, record.idempotency_key)).fetchone()
            if existing is not None:
                if existing["request_fingerprint"] != record.request_fingerprint:
                    return SaveResult(SaveOutcome.KEY_CONFLICT, None)
                return SaveResult(SaveOutcome.REPLAYED, _record(existing))
            count = self._db.execute("SELECT count(*) FROM analysis_records WHERE session_id = ?",
                                     (session_id,)).fetchone()[0]
            if count >= max_records:
                return SaveResult(SaveOutcome.LIMIT_REACHED, None)
            record_id = self._new_record_id()
            if not RECORD_ID_PATTERN.match(record_id):
                raise ValueError("generated record id has the wrong format")
            self._db.execute(
                f"""INSERT INTO analysis_records (session_id, idempotency_key, request_fingerprint, {_RECORD_COLUMNS})
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (session_id, record.idempotency_key, record.request_fingerprint, record_id, to_db_time(record.created_at),
                 to_db_time(record.expires_at), record.result_schema_version, record.extractor_rules_version,
                 record.knowledge_schema_version, record.knowledge_reviewed_at, record.model_status,
                 record.model_version, record.app_release, record.triage_level, len(record.present_symptoms),
                 _encode(list(record.present_symptoms)), _encode(dict(record.result)), record.message_text))
            self._db.execute("UPDATE sessions SET expires_at = max(expires_at, ?) WHERE id = ?",
                             (to_db_time(record.expires_at), session_id))
            created = self._db.execute(f"SELECT {_RECORD_COLUMNS} FROM analysis_records WHERE id = ?",
                                       (record_id,)).fetchone()
        return SaveResult(SaveOutcome.CREATED, _record(created))

    def list_records(self, session_id: int, now: datetime, limit: int) -> list[RecordRow]:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        rows = self._db.execute(
            f"""SELECT {_RECORD_COLUMNS} FROM analysis_records
                WHERE session_id = ? AND expires_at > ?
                ORDER BY created_at DESC, rowid DESC LIMIT ?""",
            (session_id, to_db_time(now), limit)).fetchall()
        return [_record(row) for row in rows]

    def count_records(self, session_id: int, now: datetime) -> int:
        return self._db.execute("SELECT count(*) FROM analysis_records WHERE session_id = ? AND expires_at > ?",
                                (session_id, to_db_time(now))).fetchone()[0]

    def get_record(self, session_id: int, record_id: str, now: datetime) -> RecordRow | None:
        """None for a malformed id, a missing record, an expired record and another session's record alike."""
        if not isinstance(record_id, str) or not RECORD_ID_PATTERN.match(record_id):
            return None
        row = self._db.execute(
            f"SELECT {_RECORD_COLUMNS} FROM analysis_records WHERE id = ? AND session_id = ? AND expires_at > ?",
            (record_id, session_id, to_db_time(now))).fetchone()
        return _record(row) if row else None

    def delete_record(self, session_id: int, record_id: str, now: datetime, tombstone_purge_after: datetime) -> bool:
        """Delete one of this session's records and leave a tombstone (record id only, no content)."""
        if not isinstance(record_id, str) or not RECORD_ID_PATTERN.match(record_id):
            return False
        with transaction(self._db):
            cursor = self._db.execute(
                "DELETE FROM analysis_records WHERE id = ? AND session_id = ? AND expires_at > ?",
                (record_id, session_id, to_db_time(now)))
            if cursor.rowcount != 1:
                return False
            self._add_tombstone("record", record_id, now, tombstone_purge_after)
        return True

    # ----- expiry -----

    def purge_expired(self, now: datetime) -> PurgeCounts:
        """Delete expired sessions (their records go by cascade), expired records and old tombstones, then
        checkpoint the WAL so deleted pages are not kept there. This is deletion from the live database only:
        it does not reach backups, snapshots or the storage medium (design section 7.5)."""
        stamp = to_db_time(now)
        with transaction(self._db):
            cascaded = self._db.execute(
                """SELECT count(*) FROM analysis_records
                   WHERE session_id IN (SELECT id FROM sessions WHERE expires_at <= ?)""", (stamp,)).fetchone()[0]
            sessions = self._db.execute("DELETE FROM sessions WHERE expires_at <= ?", (stamp,)).rowcount
            records = self._db.execute("DELETE FROM analysis_records WHERE expires_at <= ?", (stamp,)).rowcount
            tombstones = self._db.execute("DELETE FROM deletion_tombstones WHERE purge_after <= ?", (stamp,)).rowcount
        self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return PurgeCounts(sessions=sessions, records=records + cascaded, tombstones=tombstones)

    def tombstones(self) -> list[tuple[str, str]]:
        """(kind, ref) pairs, for a backup restore to replay deletions (Phase 5)."""
        return [(row["kind"], row["ref"]) for row in
                self._db.execute("SELECT kind, ref FROM deletion_tombstones ORDER BY kind, ref").fetchall()]

    def export_tombstones(self) -> list[tuple[str, str, str, str]]:
        """Every tombstone as stored (kind, ref, deleted_at, purge_after), to carry into a restored backup."""
        return [tuple(row) for row in self._db.execute(
            "SELECT kind, ref, deleted_at, purge_after FROM deletion_tombstones ORDER BY kind, ref").fetchall()]

    def replay_tombstones(self, tombstones: list[tuple[str, str, str, str]]) -> ReplayCounts:
        """Restore step 2 (design section 7.7): copy the live database's tombstones into this (restored) database,
        then delete every record and every session they name. Sessions are matched by token hash, so a cleared
        history stays cleared; their records go by cascade. One transaction: all or nothing."""
        with transaction(self._db):
            copied = 0
            for kind, ref, deleted_at, purge_after in tombstones:
                copied += self._db.execute(
                    """INSERT INTO deletion_tombstones (kind, ref, deleted_at, purge_after) VALUES (?, ?, ?, ?)
                       ON CONFLICT (kind, ref) DO NOTHING""", (kind, ref, deleted_at, purge_after)).rowcount
            records = self._db.execute(
                """DELETE FROM analysis_records
                   WHERE id IN (SELECT ref FROM deletion_tombstones WHERE kind = 'record')""").rowcount
            cascaded = self._db.execute(
                """SELECT count(*) FROM analysis_records WHERE session_id IN
                   (SELECT id FROM sessions WHERE token_hash IN
                    (SELECT ref FROM deletion_tombstones WHERE kind = 'session'))""").fetchone()[0]
            sessions = self._db.execute(
                """DELETE FROM sessions
                   WHERE token_hash IN (SELECT ref FROM deletion_tombstones WHERE kind = 'session')""").rowcount
        return ReplayCounts(tombstones_copied=copied, records=records + cascaded, sessions=sessions)

    def _add_tombstone(self, kind: str, ref: str, now: datetime, purge_after: datetime) -> None:
        if purge_after <= now:
            raise ValueError("tombstone purge_after must be after now")
        self._db.execute(
            """INSERT INTO deletion_tombstones (kind, ref, deleted_at, purge_after) VALUES (?, ?, ?, ?)
               ON CONFLICT (kind, ref) DO NOTHING""",
            (kind, ref, to_db_time(now), to_db_time(purge_after)))

