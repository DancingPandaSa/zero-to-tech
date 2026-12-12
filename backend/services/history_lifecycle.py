"""Backups, backup pruning, restore and purge for analysis history (design sections 7.5 and 7.7).

Input : HistorySettings (database path, backup folder, retention) and the current time, passed in so tests can
        move the clock.
Process: backup  - SQLite online backup of the live database into GERM_LAB_BACKUP_DIR, mode 0600, checked, then
                   backups older than BACKUP_RETENTION_DAYS are removed;
         restore - copy a backup next to the live database, check it, replay the live database's deletion
                   tombstones, purge what has expired by time, and (only with apply=True) move it into place;
         purge   - delete expired data from the live database and remove old backups.
Output : small result objects with counts and file names. Nothing here logs or returns record content, tokens or
         full paths. Failures raise LifecycleError with the stage and a reason that contains no data.

The scripts in backend/scripts/ are thin command-line wrappers around these functions. Restore must run with the
app stopped: it replaces the live database file.
"""

import logging
import os
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import HistorySettings
from repositories.history_db import (DIRECTORY_MODE, FILE_MODE, HistoryDatabaseError, connect, migrate,
                                     schema_version)
from repositories.history_repository import HistoryRepository, PurgeCounts, ReplayCounts

logger = logging.getLogger("germ_lab.history.lifecycle")

BACKUP_PATTERN = re.compile(r"^germ_lab-(\d{8}T\d{6}Z)\.db$")
BACKUP_TIME_FORMAT = "%Y%m%dT%H%M%SZ"
SIDE_FILE_SUFFIXES = ("-wal", "-shm", "-journal")


class LifecycleError(RuntimeError):
    """A backup, restore or purge failure. The message names the stage and the reason, never data or paths."""

    def __init__(self, stage: str, message: str):
        super().__init__(f"history {stage} failed: {message}")
        self.stage = stage


@dataclass(frozen=True)
class BackupResult:
    name: str                       # file name inside the backup folder
    pruned: tuple[str, ...]         # old backups removed afterwards


@dataclass(frozen=True)
class PurgeResult:
    counts: PurgeCounts
    pruned: tuple[str, ...]


@dataclass(frozen=True)
class RestoreReport:
    applied: bool                   # False: dry run, the live database was not touched
    replayed_live_tombstones: bool  # False only with live_db_lost=True
    replay: ReplayCounts
    purged: PurgeCounts
    sessions: int                   # left in the restored database
    records: int


# ----- backups -----

def backup_name(now: datetime) -> str:
    return f"germ_lab-{now.astimezone(timezone.utc).strftime(BACKUP_TIME_FORMAT)}.db"


def backup_time(name: str) -> datetime | None:
    """The time in a backup file name, or None for any other file (which pruning never touches)."""
    match = BACKUP_PATTERN.match(name)
    if match is None:
        return None
    try:
        return datetime.strptime(match.group(1), BACKUP_TIME_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:              # matches the pattern but is not a real date, e.g. month 13
        return None


def prune_backups(backup_dir: Path, retention_days: int, now: datetime) -> tuple[str, ...]:
    """Delete backups whose name time is retention_days or more before now. Only regular files named like a
    backup are considered; anything else in the folder is left alone. A missing folder means no backups."""
    backup_dir = Path(backup_dir)
    if not backup_dir.is_dir():
        return ()
    cutoff = now - timedelta(days=retention_days)
    removed = []
    for entry in sorted(os.scandir(backup_dir), key=lambda item: item.name):
        taken = backup_time(entry.name)
        if taken is None or not entry.is_file(follow_symlinks=False) or taken > cutoff:
            continue
        try:
            os.unlink(entry.path)
        except OSError as error:
            raise LifecycleError("backup_prune", f"cannot remove an old backup ({error.strerror})") from error
        removed.append(entry.name)
    if removed:
        logger.info("stage=backup_prune status=ok removed=%d", len(removed))
    return tuple(removed)


def create_backup(settings: HistorySettings, now: datetime) -> BackupResult:
    """Copy the live database with SQLite's online backup API (safe while the app runs), then prune old backups.

    The copy is written to a temporary 0600 file, switched to a single-file journal mode, checked with
    PRAGMA integrity_check and only then given its final name. An existing backup is never overwritten.
    """
    backup_dir = Path(settings.backup_dir)
    name = backup_name(now)
    final = backup_dir / name
    temporary = backup_dir / f".{name}.{secrets.token_hex(4)}.tmp"
    _make_private_directory(backup_dir, "backup")
    try:
        _create_private_file(temporary, "backup")
        source = _open_live(settings.db_path, "backup")
        try:
            target = sqlite3.connect(temporary, isolation_level=None)
            try:
                source.backup(target)
                # The copied header says WAL; switch the copy to a rollback journal so the backup is one file.
                target.execute("PRAGMA journal_mode = DELETE")
                _require_integrity(target, "backup")
            finally:
                target.close()
        finally:
            source.close()
        os.link(temporary, final)               # fails if the name exists: never overwrite a backup
    except FileExistsError as error:
        raise LifecycleError("backup", "a backup with this time already exists") from error
    except (sqlite3.Error, OSError) as error:
        raise LifecycleError("backup", type(error).__name__) from error
    finally:
        _remove_quietly(temporary)
    logger.info("stage=backup status=ok")
    return BackupResult(name, prune_backups(backup_dir, settings.backup_retention_days, now))


# ----- purge -----

def purge(settings: HistorySettings, now: datetime) -> PurgeResult:
    """Delete expired data from the live database (and checkpoint the WAL), then remove old backups.
    Used by the start-up and scheduled purge and by scripts/purge_history.py."""
    connection = _open_live(settings.db_path, "purge")
    try:
        counts = HistoryRepository(connection).purge_expired(now)
    except sqlite3.Error as error:
        raise LifecycleError("purge", type(error).__name__) from error
    finally:
        connection.close()
    return PurgeResult(counts, prune_backups(settings.backup_dir, settings.backup_retention_days, now))


# ----- restore -----

def restore_backup(settings: HistorySettings, backup_path: Path, now: datetime,
                   apply: bool = False, live_db_lost: bool = False) -> RestoreReport:
    """Restore a backup without bringing back deleted or expired data (design section 7.7, steps 1-4).

    1. Copy the backup next to the live database (0600) and run PRAGMA integrity_check. Refuse a file that is
       not a history database. Apply any newer migrations.
    2. Copy the live database's tombstones into the copy and delete every record and session they name.
       If the live database is missing or unreadable this is impossible: refuse unless live_db_lost=True,
       which accepts the gap described in section 7.7.
    3. Purge everything expired by time.
    4. apply=True: remove the live WAL and shared-memory files and move the copy into place (0600).
       apply=False (dry run): delete the copy and report what a restore would do. The live file is untouched.
    The app must be stopped for apply=True.
    """
    backup_path, live = Path(backup_path), Path(settings.db_path)
    if not backup_path.is_file():
        raise LifecycleError("restore", "the backup file does not exist")
    _make_private_directory(live.parent, "restore")
    temporary = live.parent / f".{live.name}.restore-{secrets.token_hex(4)}"
    try:
        _create_private_file(temporary, "restore")
        _copy_database(backup_path, temporary)
        tombstones = _live_tombstones(live, live_db_lost)
        connection = _connect_copy(temporary)
        try:
            _require_integrity(connection, "restore")
            if schema_version(connection) < 1:
                raise LifecycleError("restore", "the file is not a history database")
            migrate(connection)
            repository = HistoryRepository(connection)
            replay = repository.replay_tombstones(tombstones or [])
            purged = repository.purge_expired(now)
            sessions = connection.execute("SELECT count(*) FROM sessions").fetchone()[0]
            records = connection.execute("SELECT count(*) FROM analysis_records").fetchone()[0]
        finally:
            connection.close()
        if apply:
            for suffix in SIDE_FILE_SUFFIXES:   # stale WAL frames must never be applied to the restored file
                _remove_quietly(live.with_name(live.name + suffix))
            os.replace(temporary, live)
            os.chmod(live, FILE_MODE)
    except (sqlite3.Error, HistoryDatabaseError, OSError) as error:
        # Exactly DatabaseError (not a subclass such as OperationalError) is what SQLite raises for a damaged file.
        reason = ": the backup is damaged or not a database" if type(error) is sqlite3.DatabaseError else ""
        raise LifecycleError("restore", type(error).__name__ + reason) from error
    finally:
        _remove_quietly(temporary)
    logger.info("stage=restore status=ok applied=%s sessions=%d records=%d", apply, sessions, records)
    return RestoreReport(applied=apply, replayed_live_tombstones=tombstones is not None, replay=replay,
                         purged=purged, sessions=sessions, records=records)


def _live_tombstones(live: Path, live_db_lost: bool) -> list[tuple[str, str, str, str]] | None:
    """The live database's tombstones, or None when live_db_lost=True and the live database cannot be read."""
    try:
        connection = connect(live, must_exist=True)
        try:
            return HistoryRepository(connection).export_tombstones()
        finally:
            connection.close()
    except (sqlite3.Error, HistoryDatabaseError) as error:
        if not live_db_lost:
            raise LifecycleError("restore", "the live database is missing or unreadable, so deletions made after "
                                            "the backup cannot be replayed; see --live-db-lost") from error
        logger.warning("stage=restore status=live_db_lost tombstones=not_replayed")
        return None


def _copy_database(source: Path, target: Path) -> None:
    """Copy with the backup API from a read-only connection: the backup file itself is never changed."""
    reader = sqlite3.connect(f"file:{source.resolve().as_posix()}?mode=ro", uri=True)
    try:
        writer = sqlite3.connect(target, isolation_level=None)
        try:
            reader.backup(writer)
        finally:
            writer.close()
    finally:
        reader.close()


def _connect_copy(path: Path) -> sqlite3.Connection:
    """The copy is worked on with the app's connection settings (foreign keys for the cascade, secure_delete)."""
    connection = connect(path, must_exist=True)
    connection.execute("PRAGMA journal_mode = DELETE")
    return connection


# ----- helpers -----

def _open_live(db_path: Path, stage: str) -> sqlite3.Connection:
    try:
        return connect(db_path, must_exist=True)        # never creates an empty database
    except HistoryDatabaseError as error:
        raise LifecycleError(stage, "the live database cannot be opened") from error


def _require_integrity(connection: sqlite3.Connection, stage: str) -> None:
    rows = [row[0] for row in connection.execute("PRAGMA integrity_check").fetchall()]
    if rows != ["ok"]:
        raise LifecycleError(stage, "PRAGMA integrity_check did not return ok")


def _make_private_directory(path: Path, stage: str) -> None:
    try:
        if not path.exists():
            path.mkdir(parents=True, mode=DIRECTORY_MODE)
            os.chmod(path, DIRECTORY_MODE)              # mkdir's mode is reduced by the umask
    except OSError as error:
        raise LifecycleError(stage, f"cannot create the folder ({error.strerror})") from error


def _create_private_file(path: Path, stage: str) -> None:
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, FILE_MODE)
        os.close(descriptor)
        os.chmod(path, FILE_MODE)
    except OSError as error:
        raise LifecycleError(stage, f"cannot create a private temporary file ({error.strerror})") from error


def _remove_quietly(path: Path) -> None:
    """Remove a file that may not exist. Other errors still surface: nothing is swallowed silently."""
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
