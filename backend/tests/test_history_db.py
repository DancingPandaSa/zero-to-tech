"""Phase 1: history database creation, connection settings, transactions and versioned migrations.

Every test uses its own temporary database file (pytest's tmp_path); nothing touches backend/var/.
"""

import logging
import sqlite3
import stat

import pytest

from repositories.history_db import (
    MIGRATIONS, SCHEMA_VERSION, HistoryDatabaseError, Migration, connect, migrate, open_database,
    schema_version, transaction,
)

EXPECTED_TABLES = {"sessions", "analysis_records", "deletion_tombstones"}
EXPECTED_INDEXES = {"idx_sessions_expires", "idx_records_session_created", "idx_records_expires",
                    "idx_tombstones_purge"}


def _names(connection, kind):
    return {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type = ? AND name NOT LIKE 'sqlite_%'", (kind,))}


def _schema(connection):
    return sorted(tuple(row) for row in connection.execute("SELECT type, name, sql FROM sqlite_master"))


def test_empty_file_becomes_the_current_schema(tmp_path):
    db = open_database(tmp_path / "history.db")
    assert schema_version(db) == SCHEMA_VERSION == 2
    assert _names(db, "table") == EXPECTED_TABLES
    assert EXPECTED_INDEXES <= _names(db, "index")
    assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert db.execute("PRAGMA secure_delete").fetchone()[0] == 1
    db.close()


def test_repeated_migration_is_a_no_op(tmp_path):
    path = tmp_path / "history.db"
    first = open_database(path)
    before = _schema(first)
    first.close()
    second = open_database(path)
    assert migrate(second) == (2, 2)
    assert _schema(second) == before
    second.close()


def test_folder_and_file_are_private(tmp_path):
    path = tmp_path / "nested" / "var" / "history.db"
    open_database(path).close()
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_a_newer_schema_is_refused_and_left_untouched(tmp_path):
    path = tmp_path / "history.db"
    db = open_database(path)
    db.execute("PRAGMA user_version = 99")
    db.close()
    with pytest.raises(HistoryDatabaseError, match="newer than supported") as caught:
        open_database(path)
    assert caught.value.stage == "migrate"
    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone()[0] == 99
    check.close()


def test_a_failing_migration_is_rolled_back_completely(tmp_path):
    db = open_database(tmp_path / "history.db")
    broken = MIGRATIONS + (Migration(len(MIGRATIONS) + 1, "synthetic broken step", (
        "CREATE TABLE synthetic_extra (value TEXT)",   # would succeed on its own ...
        "THIS IS NOT SQL",                              # ... but this statement fails
    )),)
    with pytest.raises(HistoryDatabaseError, match=f"migration {len(MIGRATIONS) + 1} failed"):
        migrate(db, broken)
    assert schema_version(db) == SCHEMA_VERSION          # the version did not move
    assert "synthetic_extra" not in _names(db, "table")  # and the first statement was undone
    db.close()


def test_migrations_must_be_numbered_without_gaps(tmp_path):
    db = connect(tmp_path / "history.db")
    with pytest.raises(HistoryDatabaseError, match="without gaps"):
        migrate(db, (Migration(2, "gap", ("SELECT 1",)),))
    db.close()


def test_transaction_commits_on_success_and_rolls_back_on_error(tmp_path):
    db = open_database(tmp_path / "history.db")
    with transaction(db):
        db.execute("INSERT INTO deletion_tombstones VALUES ('record', 'kept', 'a', 'b')")
    with pytest.raises(RuntimeError, match="synthetic failure"):
        with transaction(db):
            db.execute("INSERT INTO deletion_tombstones VALUES ('record', 'discarded', 'a', 'b')")
            raise RuntimeError("synthetic failure")
    assert [row[0] for row in db.execute("SELECT ref FROM deletion_tombstones")] == ["kept"]
    assert db.in_transaction is False
    db.close()


def test_unknown_transaction_mode_is_rejected(tmp_path):
    db = connect(tmp_path / "history.db")
    with pytest.raises(ValueError):
        with transaction(db, mode="SOMETIMES"):
            pass
    db.close()


def test_an_impossible_location_fails_with_the_prepare_stage(tmp_path):
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("synthetic file")
    with pytest.raises(HistoryDatabaseError) as caught:
        open_database(blocker / "history.db")
    assert caught.value.stage == "prepare"


def test_logs_contain_versions_but_not_the_database_path(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="germ_lab.history.db")
    open_database(tmp_path / "private-location" / "history.db").close()
    text = caplog.text
    assert "stage=migrate status=ok version=1" in text and "stage=migrate status=ok version=2" in text
    assert "private-location" not in text


def test_a_version_1_database_is_upgraded_to_version_2(tmp_path):
    """Migrations are cumulative: a file created by the Phase 1 code gains the new column without losing data."""
    path = tmp_path / "history.db"
    db = connect(path)
    migrate(db, MIGRATIONS[:1])
    db.execute("INSERT INTO deletion_tombstones VALUES ('record', 'kept', 'a', 'b')")
    assert migrate(db) == (1, 2)
    columns = {row[1] for row in db.execute("PRAGMA table_info(analysis_records)")}
    assert "request_fingerprint" in columns
    assert db.execute("SELECT ref FROM deletion_tombstones").fetchone()[0] == "kept"
    db.close()


def test_per_request_connections_never_create_a_missing_database(tmp_path):
    with pytest.raises(HistoryDatabaseError) as caught:
        connect(tmp_path / "missing.db", must_exist=True)
    assert caught.value.stage == "connect"
    assert not (tmp_path / "missing.db").exists()
