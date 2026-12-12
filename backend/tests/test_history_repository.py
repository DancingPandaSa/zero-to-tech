"""Phase 1: session-scoped repository operations, constraints, isolation and expiry.

All data is synthetic (tests/history_support.py). Each test gets a fresh temporary database.
"""

import sqlite3
from pathlib import Path

import pytest

from repositories.history_db import open_database
from repositories.history_repository import HistoryRepository, SaveOutcome, to_db_time
from tests.history_support import (
    DAY, SYNTHETIC_MARKER, SYNTHETIC_MESSAGES, T0, new_key, synthetic_record, token_hash,
)

LIMIT = 100


@pytest.fixture
def db(tmp_path):
    connection = open_database(tmp_path / "history.db")
    yield connection
    connection.close()


@pytest.fixture
def repo(db):
    return HistoryRepository(db)


def _session(repo, name="a", now=T0, days=30):
    return repo.create_session(token_hash(name), now, now + days * DAY)


def _save(repo, session, number=1, **kwargs):
    return repo.save_record(session.id, synthetic_record(number, **kwargs), T0, LIMIT)


# ----- fixtures are synthetic -----

def test_fixture_messages_are_marked_synthetic():
    assert all(message.startswith(SYNTHETIC_MARKER) for message in SYNTHETIC_MESSAGES)


def test_unmarked_messages_cannot_enter_a_test_record():
    with pytest.raises(AssertionError, match="synthetic"):
        synthetic_record(1, message="an unmarked sentence")


# ----- sessions -----

def test_create_and_find_an_active_session(repo):
    created = _session(repo)
    found = repo.find_active_session(token_hash("a"), T0 + DAY)
    assert found == created
    assert repo.find_active_session(token_hash("unknown"), T0) is None
    assert repo.find_active_session("not-a-hash", T0) is None


def test_an_expired_session_is_treated_as_absent(repo):
    _session(repo, days=30)
    assert repo.find_active_session(token_hash("a"), T0 + 30 * DAY) is None


def test_session_token_hashes_are_unique_and_well_formed(repo, db):
    _session(repo)
    with pytest.raises(sqlite3.IntegrityError):
        _session(repo)
    with pytest.raises(ValueError):
        repo.create_session("short", T0, T0 + DAY)
    with pytest.raises(sqlite3.IntegrityError):    # the CHECK constraint backs up the Python check
        db.execute("INSERT INTO sessions (token_hash, created_at, last_seen_at, expires_at) VALUES ('x', 'a', 'a', 'b')")


def test_session_cap_counts_only_active_sessions(repo):
    _session(repo, "a", days=1)
    _session(repo, "b")
    assert repo.create_session(token_hash("c"), T0, T0 + DAY, max_sessions=2) is None
    later = T0 + 2 * DAY                                  # "a" has expired by now
    assert repo.create_session(token_hash("c"), later, later + DAY, max_sessions=2) is not None


def test_sliding_expiry_moves_forward_only_and_ignores_expired_sessions(repo):
    session = _session(repo, days=30)
    assert repo.extend_session(session.id, T0 + 10 * DAY, T0 + 40 * DAY) is True
    assert repo.find_active_session(token_hash("a"), T0 + 39 * DAY).expires_at == T0 + 40 * DAY
    assert repo.extend_session(session.id, T0 + 11 * DAY, T0 + 20 * DAY) is True   # never shortened
    assert repo.find_active_session(token_hash("a"), T0 + 39 * DAY) is not None
    assert repo.extend_session(session.id, T0 + 41 * DAY, T0 + 70 * DAY) is False  # already expired


# ----- records: constraints -----

def test_foreign_key_rejects_a_record_for_a_missing_session(db):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        db.execute("""INSERT INTO analysis_records (id, session_id, idempotency_key, created_at, expires_at,
            result_schema_version, extractor_rules_version, knowledge_schema_version, knowledge_reviewed_at,
            model_status, triage_level, present_count, present_symptoms, result_json)
            VALUES ('AAAAAAAAAAAAAAAAAAAAAA', 999, ?, 'a', 'b', 1, 'v4', 's', 'r', 'm', 'none', 0, '[]', '{}')""",
                   (new_key(1),))


def test_save_creates_a_record_with_versions_and_no_text_by_default(repo):
    session = _session(repo)
    result = _save(repo, session)
    assert result.outcome is SaveOutcome.CREATED
    record = result.record
    assert len(record.id) == 22
    assert record.message_text is None
    assert record.present_symptoms == ("cough", "fever") and record.present_count == 2
    assert (record.result_schema_version, record.extractor_rules_version, record.app_release) == (1, "v4", "test")
    assert record.result["triage"] == {"level": "none", "matched_sign_ids": []}
    assert record.expires_at == T0 + 30 * DAY


def test_text_is_stored_only_when_given(repo):
    session = _session(repo)
    record = _save(repo, session, message=SYNTHETIC_MESSAGES[0]).record
    assert repo.get_record(session.id, record.id, T0).message_text == SYNTHETIC_MESSAGES[0]


def test_repeated_save_with_the_same_content_returns_the_original(repo, db):
    session = _session(repo)
    first = _save(repo, session, 7)
    again = repo.save_record(session.id, synthetic_record(7), T0 + DAY, LIMIT)
    assert again.outcome is SaveOutcome.REPLAYED
    assert again.record == first.record
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 1


def test_the_same_key_with_different_content_is_a_conflict_and_changes_nothing(repo, db):
    session = _session(repo)
    first = _save(repo, session, 7)
    conflict = repo.save_record(session.id, synthetic_record(7, message=SYNTHETIC_MESSAGES[1]), T0 + DAY, LIMIT)
    assert conflict.outcome is SaveOutcome.KEY_CONFLICT and conflict.record is None
    assert repo.get_record(session.id, first.record.id, T0) == first.record
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 1


def test_idempotency_is_scoped_to_the_session(repo):
    a, b = _session(repo, "a"), _session(repo, "b")
    first, second = _save(repo, a, 7), _save(repo, b, 7)
    assert first.outcome is second.outcome is SaveOutcome.CREATED
    assert first.record.id != second.record.id


def test_database_enforces_one_record_per_session_and_key(repo, db):
    session = _session(repo)
    _save(repo, session, 7)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        db.execute("""INSERT INTO analysis_records (id, session_id, idempotency_key, created_at, expires_at,
            result_schema_version, extractor_rules_version, knowledge_schema_version, knowledge_reviewed_at,
            model_status, triage_level, present_count, present_symptoms, result_json)
            VALUES ('BBBBBBBBBBBBBBBBBBBBBB', ?, ?, 'a', 'b', 1, 'v4', 's', 'r', 'm', 'none', 0, '[]', '{}')""",
                   (session.id, new_key(7)))


def test_record_limit_per_session(repo):
    session = _session(repo)
    for number in range(1, 4):
        assert repo.save_record(session.id, synthetic_record(number), T0, 3).outcome is SaveOutcome.CREATED
    blocked = repo.save_record(session.id, synthetic_record(4), T0, 3)
    assert blocked.outcome is SaveOutcome.LIMIT_REACHED and blocked.record is None
    assert repo.save_record(session.id, synthetic_record(1), T0, 3).outcome is SaveOutcome.REPLAYED


def test_expired_records_free_their_slot_and_their_key(repo):
    session = _session(repo, days=60)
    repo.save_record(session.id, synthetic_record(1, retention=DAY), T0, 1)
    later = T0 + 2 * DAY
    again = repo.save_record(session.id, synthetic_record(1, created_at=later), later, 1)
    assert again.outcome is SaveOutcome.CREATED


def test_saving_needs_an_active_session(repo):
    session = _session(repo, days=1)
    later = T0 + 2 * DAY
    result = repo.save_record(session.id, synthetic_record(1, created_at=later), later, LIMIT)
    assert result.outcome is SaveOutcome.SESSION_NOT_ACTIVE


@pytest.mark.parametrize("result", [
    {"symptoms": {"fever": {"status": "present", "evidence": "synthetic words"}}},
    {"context": {"age_60_plus": True}},
    {"items": [{"sex": "female"}]},
    {"contact_with_confirmed": False},
])
def test_raw_evidence_and_context_are_refused(repo, db, result):
    session = _session(repo)
    with pytest.raises(ValueError, match="must not be stored"):
        repo.save_record(session.id, synthetic_record(1, result=result), T0, LIMIT)
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 0


def test_invalid_records_are_refused(repo, db):
    session = _session(repo)
    with pytest.raises(ValueError, match="request_fingerprint"):
        repo.save_record(session.id, synthetic_record(1, request_fingerprint="short"), T0, LIMIT)
    with pytest.raises(ValueError, match="idempotency_key"):
        repo.save_record(session.id, synthetic_record(1, idempotency_key="not-a-uuid"), T0, LIMIT)
    with pytest.raises(ValueError, match="1000"):
        repo.save_record(session.id, synthetic_record(1, message=SYNTHETIC_MARKER + "x" * 1000), T0, LIMIT)
    with pytest.raises(ValueError, match="timezone"):
        repo.save_record(session.id, synthetic_record(1, created_at=T0.replace(tzinfo=None)), T0, LIMIT)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):     # triage level is checked by the database
        repo.save_record(session.id, synthetic_record(1, triage_level="urgent"), T0, LIMIT)
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 0


# ----- isolation -----

def test_one_session_cannot_see_or_delete_another_sessions_records(repo):
    a, b = _session(repo, "a"), _session(repo, "b")
    record = _save(repo, a).record
    assert repo.get_record(b.id, record.id, T0) is None
    assert repo.list_records(b.id, T0, LIMIT) == []
    assert repo.count_records(b.id, T0) == 0
    assert repo.delete_record(b.id, record.id, T0, T0 + 8 * DAY) is False
    assert repo.get_record(a.id, record.id, T0) == record   # still there for its owner


def test_malformed_ids_behave_like_missing_ones(repo):
    session = _session(repo)
    for record_id in ("", "short", "x" * 23, "' OR 1=1 --xxxxxxxxxxx", None):
        assert repo.get_record(session.id, record_id, T0) is None
        assert repo.delete_record(session.id, record_id, T0, T0 + DAY) is False


# ----- listing and logical expiry -----

def test_list_is_newest_first_and_limited(repo):
    session = _session(repo)
    for number in range(1, 4):
        repo.save_record(session.id, synthetic_record(number, created_at=T0 + number * DAY / 24), T0, LIMIT)
    listed = repo.list_records(session.id, T0 + DAY, 2)
    assert [record.created_at for record in listed] == [T0 + 3 * DAY / 24, T0 + 2 * DAY / 24]


def test_expired_records_are_hidden_before_they_are_purged(repo, db):
    session = _session(repo, days=60)
    record = _save(repo, session, retention=DAY).record
    later = T0 + 2 * DAY
    assert repo.get_record(session.id, record.id, later) is None
    assert repo.list_records(session.id, later, LIMIT) == []
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 1   # still physically present


# ----- deletion, revocation and cascade -----

def test_deleting_a_record_leaves_a_tombstone_without_content(repo, db):
    session = _session(repo)
    record = _save(repo, session, message=SYNTHETIC_MESSAGES[0]).record
    assert repo.delete_record(session.id, record.id, T0, T0 + 8 * DAY) is True
    assert repo.delete_record(session.id, record.id, T0, T0 + 8 * DAY) is False
    assert repo.tombstones() == [("record", record.id)]
    row = db.execute("SELECT * FROM deletion_tombstones").fetchone()
    assert SYNTHETIC_MARKER not in " ".join(str(value) for value in tuple(row))


def test_revoking_a_session_deletes_its_records_and_records_the_revocation(repo, db):
    session = _session(repo)
    _save(repo, session, 1)
    _save(repo, session, 2)
    assert repo.revoke_session(session.id, T0, T0 + 8 * DAY) is True
    assert repo.find_active_session(token_hash("a"), T0) is None
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 0
    assert repo.tombstones() == [("session", token_hash("a"))]
    assert repo.revoke_session(session.id, T0, T0 + 8 * DAY) is False


def test_foreign_key_cascade_on_direct_session_delete(repo, db):
    session = _session(repo)
    _save(repo, session)
    db.execute("DELETE FROM sessions WHERE id = ?", (session.id,))
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 0


def test_a_failed_revocation_changes_nothing(repo, db, monkeypatch):
    session = _session(repo)
    _save(repo, session)

    original = repo._add_tombstone

    def add_then_fail(*args):
        original(*args)                                      # the tombstone is written ...
        raise RuntimeError("synthetic failure")              # ... then the transaction fails before the DELETE

    monkeypatch.setattr(repo, "_add_tombstone", add_then_fail)
    with pytest.raises(RuntimeError):
        repo.revoke_session(session.id, T0, T0 + 8 * DAY)
    assert repo.find_active_session(token_hash("a"), T0) is not None
    assert repo.tombstones() == []
    assert db.execute("SELECT count(*) FROM analysis_records").fetchone()[0] == 1


# ----- purge -----

def test_purge_removes_only_expired_data(repo, db):
    expired = _session(repo, "old", days=1)
    # Expires with its session and goes by cascade. (A 30-day record would keep the session alive: Phase 5.)
    _save(repo, expired, 1, retention=DAY)
    active = _session(repo, "new", days=60)
    _save(repo, active, 2, retention=DAY)                    # expired record in an active session
    kept = _save(repo, active, 3).record
    deleted = _save(repo, active, 4).record
    repo.delete_record(active.id, deleted.id, T0, T0 + DAY)  # tombstone due after one day

    counts = repo.purge_expired(T0 + 2 * DAY)
    assert (counts.sessions, counts.records, counts.tombstones) == (1, 2, 1)
    assert repo.list_records(active.id, T0 + 2 * DAY, LIMIT) == [kept]
    assert repo.tombstones() == []
    assert repo.purge_expired(T0 + 2 * DAY) == type(counts)(0, 0, 0)


def test_purge_checkpoints_the_wal_and_overwrites_deleted_text(tmp_path):
    """secure_delete overwrites deleted rows in the main file, and the TRUNCATE checkpoint empties the WAL.
    This shows the live database only: it says nothing about backups, snapshots or the disk itself."""
    path = tmp_path / "history.db"
    db = open_database(path)
    repo = HistoryRepository(db)
    session = _session(repo, days=60)
    marker = f"{SYNTHETIC_MARKER} unique-marker-4711"
    _save(repo, session, message=marker, retention=DAY)
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    assert marker.encode() in path.read_bytes()             # the text really was written to the file

    repo.purge_expired(T0 + 2 * DAY)
    assert marker.encode() not in path.read_bytes()
    wal = Path(f"{path}-wal")
    assert not wal.exists() or wal.stat().st_size == 0
    db.close()


def test_timestamps_are_fixed_width_utc_text():
    assert to_db_time(T0) == "2030-01-01T09:00:00.000000Z"
    with pytest.raises(ValueError):
        to_db_time(T0.replace(tzinfo=None))
