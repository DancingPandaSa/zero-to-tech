"""SQLite connection management and versioned migrations for Germ Detective analysis history.

Input : a database file path (from config.history_settings().db_path, or a temporary path in tests).
Process: create the folder and file with owner-only permissions, open a connection with the required
         per-connection settings, switch the file to WAL, and apply any missing numbered migrations.
Output : an open sqlite3.Connection in autocommit mode; callers group writes with transaction().

Design: docs/germ-detective/history-design.md, section 3. Phase 1: nothing calls this at application
start-up yet. Log lines carry stage, status and versions only: never paths, tokens or record content.
"""

import logging
import os
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("germ_lab.history.db")

DIRECTORY_MODE = 0o700
FILE_MODE = 0o600
BUSY_TIMEOUT_MS = 5000


class HistoryDatabaseError(RuntimeError):
    """A history database failure with the stage it happened in (connect, migrate, ...)."""

    def __init__(self, stage: str, message: str):
        super().__init__(f"history database {stage} failed: {message}")
        self.stage = stage


@dataclass(frozen=True)
class Migration:
    version: int
    description: str
    statements: tuple[str, ...]


# Append new migrations; never edit one that has shipped. Each runs in its own transaction together
# with the PRAGMA user_version update, so a migration is applied completely or not at all.
MIGRATIONS: tuple[Migration, ...] = (
    Migration(1, "sessions, analysis records and deletion tombstones", (
        """
        CREATE TABLE sessions (
            id            INTEGER PRIMARY KEY,
            token_hash    TEXT    NOT NULL UNIQUE CHECK (length(token_hash) = 64),
            created_at    TEXT    NOT NULL,
            last_seen_at  TEXT    NOT NULL,
            expires_at    TEXT    NOT NULL
        )
        """,
        "CREATE INDEX idx_sessions_expires ON sessions (expires_at)",
        """
        CREATE TABLE analysis_records (
            id                        TEXT    PRIMARY KEY CHECK (length(id) = 22),
            session_id                INTEGER NOT NULL REFERENCES sessions (id) ON DELETE CASCADE,
            idempotency_key           TEXT    NOT NULL CHECK (length(idempotency_key) = 36),
            created_at                TEXT    NOT NULL,
            expires_at                TEXT    NOT NULL,
            result_schema_version     INTEGER NOT NULL CHECK (result_schema_version >= 1),
            extractor_rules_version   TEXT    NOT NULL,
            knowledge_schema_version  TEXT    NOT NULL,
            knowledge_reviewed_at     TEXT    NOT NULL,
            model_status              TEXT    NOT NULL,
            model_version             TEXT,
            app_release               TEXT,
            triage_level              TEXT    NOT NULL CHECK (triage_level IN ('none', 'emergency')),
            present_count             INTEGER NOT NULL CHECK (present_count >= 0),
            present_symptoms          TEXT    NOT NULL CHECK (json_valid(present_symptoms)
                                                              AND json_type(present_symptoms) = 'array'),
            result_json               TEXT    NOT NULL CHECK (json_valid(result_json)
                                                              AND json_type(result_json) = 'object'),
            message_text              TEXT    CHECK (message_text IS NULL OR length(message_text) <= 1000),
            UNIQUE (session_id, idempotency_key)
        )
        """,
        "CREATE INDEX idx_records_session_created ON analysis_records (session_id, created_at DESC)",
        "CREATE INDEX idx_records_expires ON analysis_records (expires_at)",
        """
        CREATE TABLE deletion_tombstones (
            kind         TEXT NOT NULL CHECK (kind IN ('record', 'session')),
            ref          TEXT NOT NULL,
            deleted_at   TEXT NOT NULL,
            purge_after  TEXT NOT NULL,
            PRIMARY KEY (kind, ref)
        ) WITHOUT ROWID
        """,
        "CREATE INDEX idx_tombstones_purge ON deletion_tombstones (purge_after)",
    )),
    # Phase 3: a keyed fingerprint (HMAC) of the save request, so the same idempotency key sent with different
    # content is detected instead of silently returning the first record (design section 7.6).
    Migration(2, "request fingerprint for idempotent saves", (
        """
        ALTER TABLE analysis_records ADD COLUMN request_fingerprint TEXT
            CHECK (request_fingerprint IS NULL OR length(request_fingerprint) = 64)
        """,
    )),
)

SCHEMA_VERSION = MIGRATIONS[-1].version


def prepare_location(db_path: Path) -> None:
    """Create the parent folder (0700) and an empty database file (0600) if they do not exist."""
    db_path = Path(db_path)
    try:
        if not db_path.parent.exists():
            db_path.parent.mkdir(parents=True, mode=DIRECTORY_MODE)
            os.chmod(db_path.parent, DIRECTORY_MODE)   # mkdir's mode is reduced by the umask
        descriptor = os.open(db_path, os.O_CREAT | os.O_RDWR, FILE_MODE)
        os.close(descriptor)
        os.chmod(db_path, FILE_MODE)
    except OSError as error:
        raise HistoryDatabaseError("prepare", f"cannot create the database file ({error.strerror})") from error


def connect(db_path: Path, must_exist: bool = False) -> sqlite3.Connection:
    """Open a connection with the settings SQLite applies per connection, not per file.

    must_exist=True (used per request) never creates a file: if the database disappeared after start-up, the
    request fails instead of silently creating an empty database without a schema.
    """
    try:
        # isolation_level=None: autocommit. Transactions are explicit (transaction()), so it is always
        # visible in the code where one starts and ends. check_same_thread=False: FastAPI may open the
        # connection in one worker thread and use it in another; each request still uses its own connection.
        target = f"file:{Path(db_path).resolve().as_posix()}?mode=rw" if must_exist else Path(db_path)
        connection = sqlite3.connect(target, uri=must_exist, isolation_level=None,
                                     timeout=BUSY_TIMEOUT_MS / 1000, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")        # off by default in SQLite
        connection.execute("PRAGMA secure_delete = ON")       # overwrite deleted content in the main file
        connection.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    except sqlite3.Error as error:
        raise HistoryDatabaseError("connect", type(error).__name__) from error
    if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        connection.close()
        raise HistoryDatabaseError("connect", "foreign key enforcement is not available")
    return connection


@contextmanager
def transaction(connection: sqlite3.Connection, mode: str = "IMMEDIATE") -> Iterator[sqlite3.Connection]:
    """Run a block as one transaction: COMMIT on success, ROLLBACK on any exception (then re-raise).

    IMMEDIATE takes the write lock at BEGIN, so a check ("is this key already saved?") and the write
    that depends on it cannot be interleaved with another writer.
    """
    if mode not in ("DEFERRED", "IMMEDIATE", "EXCLUSIVE"):
        raise ValueError(f"unknown transaction mode: {mode}")
    connection.execute(f"BEGIN {mode}")
    try:
        yield connection
    except BaseException:
        connection.execute("ROLLBACK")
        raise
    connection.execute("COMMIT")


def schema_version(connection: sqlite3.Connection) -> int:
    return connection.execute("PRAGMA user_version").fetchone()[0]


def migrate(connection: sqlite3.Connection, migrations: Sequence[Migration] = MIGRATIONS) -> tuple[int, int]:
    """Apply missing migrations in order. Returns (version before, version after). Safe to repeat."""
    versions = [migration.version for migration in migrations]
    if versions != list(range(1, len(migrations) + 1)):
        raise HistoryDatabaseError("migrate", "migrations must be numbered 1, 2, 3, ... without gaps")
    before = schema_version(connection)
    latest = versions[-1] if versions else 0
    if before > latest:
        raise HistoryDatabaseError("migrate", f"database schema version {before} is newer than supported ({latest})")
    for migration in migrations[before:]:
        try:
            with transaction(connection):
                for statement in migration.statements:
                    connection.execute(statement)
                connection.execute(f"PRAGMA user_version = {int(migration.version)}")
        except sqlite3.Error as error:
            logger.error("stage=migrate status=failed version=%d error=%s", migration.version, type(error).__name__)
            raise HistoryDatabaseError("migrate", f"migration {migration.version} failed") from error
        logger.info("stage=migrate status=ok version=%d", migration.version)
    return before, schema_version(connection)


def open_database(db_path: Path) -> sqlite3.Connection:
    """Prepare the location, connect, switch to WAL and migrate. The caller closes the connection."""
    prepare_location(db_path)
    connection = connect(db_path)
    try:
        mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        if str(mode).lower() != "wal":
            raise HistoryDatabaseError("connect", f"journal mode is {mode}, expected wal")
        migrate(connection)
    except BaseException:
        connection.close()
        raise
    return connection
