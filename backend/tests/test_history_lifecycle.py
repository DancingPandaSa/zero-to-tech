"""Phase 5: lifecycle and privacy hardening. Retention, the session/record invariant, backups, backup retention and
restore with deletion replay (docs/germ-detective/history-design.md sections 7.5 and 7.7).

Synthetic data only (tests/history_support.py); every test uses its own temporary folder and an injected clock.
"""

import os
import sqlite3
import stat
from datetime import timedelta

import pytest

from config import ConfigError, history_settings
from repositories.history_db import MIGRATIONS, connect, migrate, open_database, schema_version
from repositories.history_repository import HistoryRepository, ReplayCounts
from scripts import backup_history_db as backup_script
from scripts import purge_history as purge_script
from scripts import restore_history_db as restore_script
from services.history_lifecycle import (LifecycleError, backup_name, create_backup, prune_backups, purge,
                                        restore_backup)
from services.history_runtime import HistoryRuntime
from tests.history_support import DAY, SYNTHETIC_MARKER, T0, synthetic_record, token_hash

LIMIT = 100
HOUR = timedelta(hours=1)
MINUTE = timedelta(minutes=1)


@pytest.fixture
def repo(tmp_path):
    connection = open_database(tmp_path / "history.db")
    yield HistoryRepository(connection)
    connection.close()


# ----- a session never ends before its newest record (design 7.5) -----

def test_a_save_keeps_the_session_alive_at_least_as_long_as_the_new_record(repo):
    session = repo.create_session(token_hash("a"), T0, T0 + 30 * DAY)
    later = T0 + 30 * MINUTE                       # within the hour in which sliding expiry does not write
    saved = repo.save_record(session.id, synthetic_record(1, created_at=later), later, LIMIT).record
    assert saved.expires_at == later + 30 * DAY

    just_before_record_expiry = saved.expires_at - MINUTE
    assert repo.find_active_session(token_hash("a"), just_before_record_expiry) is not None
    repo.purge_expired(just_before_record_expiry)
    assert [r.id for r in repo.list_records(session.id, just_before_record_expiry, LIMIT)] == [saved.id]


def test_the_cascade_never_removes_a_record_early_even_with_a_shorter_session(repo):
    session = repo.create_session(token_hash("b"), T0, T0 + 7 * DAY)        # session shorter than retention
    saved = repo.save_record(session.id, synthetic_record(1, created_at=T0), T0, LIMIT).record
    repo.purge_expired(T0 + 29 * DAY)
    assert [r.id for r in repo.list_records(session.id, T0 + 29 * DAY, LIMIT)] == [saved.id]
    repo.purge_expired(T0 + 30 * DAY)                                       # expires on time, not later
    assert repo.list_records(session.id, T0 + 30 * DAY, LIMIT) == []
    assert repo.find_active_session(token_hash("b"), T0 + 30 * DAY) is None


def test_a_save_never_shortens_the_session(repo):
    session = repo.create_session(token_hash("c"), T0, T0 + 60 * DAY)
    repo.save_record(session.id, synthetic_record(1, created_at=T0), T0, LIMIT)
    assert repo.find_active_session(token_hash("c"), T0 + 59 * DAY) is not None


# ----- shared helpers for backups and restore -----

MESSAGE_TO_DELETE = "Synthetic example: phrase that must not survive a deletion."


def settings_for(tmp_path, **overrides):
    env = {"GERM_LAB_DB_PATH": str(tmp_path / "live" / "germ_lab.db"),
           "GERM_LAB_BACKUP_DIR": str(tmp_path / "backups"), **overrides}
    return history_settings(env)


@pytest.fixture
def live(tmp_path):
    """A live database with two sessions: A with records 1 and 2 (2 keeps its text), B with record 3."""
    settings = settings_for(tmp_path)
    connection = open_database(settings.db_path)
    repository = HistoryRepository(connection)
    a = repository.create_session(token_hash("a"), T0, T0 + 30 * DAY)
    b = repository.create_session(token_hash("b"), T0, T0 + 30 * DAY)
    ids = {
        "a1": repository.save_record(a.id, synthetic_record(1), T0, LIMIT).record.id,
        "a2": repository.save_record(a.id, synthetic_record(2, message=MESSAGE_TO_DELETE), T0, LIMIT).record.id,
        "b3": repository.save_record(b.id, synthetic_record(3), T0, LIMIT).record.id,
    }
    yield settings, connection, repository, {"a": a, "b": b, **ids}
    connection.close()


def record_ids(path):
    connection = sqlite3.connect(path)
    try:
        return sorted(row[0] for row in connection.execute("SELECT id FROM analysis_records"))
    finally:
        connection.close()


def token_hashes(path):
    connection = sqlite3.connect(path)
    try:
        return sorted(row[0] for row in connection.execute("SELECT token_hash FROM sessions"))
    finally:
        connection.close()


def mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


# ----- backups -----

def test_a_backup_is_a_private_checked_single_file_with_a_timestamped_name(live):
    settings, *_ , ids = live
    result = create_backup(settings, T0 + HOUR)
    assert result.name == "germ_lab-20300101T100000Z.db" and result.pruned == ()
    backup = settings.backup_dir / result.name
    assert mode(backup) == 0o600 and mode(settings.backup_dir) == 0o700
    assert os.listdir(settings.backup_dir) == [result.name]            # no -wal, -journal or temporary file
    connection = sqlite3.connect(backup)
    try:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    finally:
        connection.close()
    assert record_ids(backup) == sorted([ids["a1"], ids["a2"], ids["b3"]])


def test_a_backup_never_overwrites_an_existing_one(live):
    settings, *_ = live
    first = create_backup(settings, T0)
    before = (settings.backup_dir / first.name).read_bytes()
    with pytest.raises(LifecycleError, match="already exists"):
        create_backup(settings, T0)
    assert (settings.backup_dir / first.name).read_bytes() == before
    assert os.listdir(settings.backup_dir) == [first.name]


def test_a_backup_needs_the_live_database_and_never_creates_one(tmp_path):
    settings = settings_for(tmp_path)
    with pytest.raises(LifecycleError, match="cannot be opened"):
        create_backup(settings, T0)
    assert not settings.db_path.exists()
    assert os.listdir(settings.backup_dir) == []


def test_pruning_removes_backups_at_the_retention_age_and_nothing_else(tmp_path):
    folder = tmp_path / "backups"
    folder.mkdir()
    now = T0 + 10 * DAY
    names = {
        "old": backup_name(now - 7 * DAY),                       # exactly 7 days: removed
        "older": backup_name(now - 9 * DAY),                     # removed
        "young": backup_name(now - 7 * DAY + timedelta(seconds=1)),
        "today": backup_name(now),
        "future": backup_name(now + DAY),                        # clock skew: kept, never guessed at
    }
    for name in names.values():
        (folder / name).write_bytes(b"synthetic")
    others = ["notes.txt", "germ_lab-latest.db", "germ_lab-20301301T000000Z.db", "germ_lab-20200101T000000Z.db-wal"]
    for name in others:
        (folder / name).write_bytes(b"synthetic")
    (folder / "germ_lab-20200102T000000Z.db").mkdir()            # named like a backup, but a folder
    removed = prune_backups(folder, 7, now)
    assert sorted(removed) == sorted([names["old"], names["older"]])
    assert sorted(os.listdir(folder)) == sorted([names["young"], names["today"], names["future"], *others,
                                                 "germ_lab-20200102T000000Z.db"])
    assert prune_backups(tmp_path / "missing", 7, now) == ()


def test_creating_a_backup_prunes_old_ones(live):
    settings, *_ = live
    old = create_backup(settings, T0).name
    newer = create_backup(settings, T0 + 7 * DAY)
    assert newer.pruned == (old,)
    assert os.listdir(settings.backup_dir) == [newer.name]


def test_the_scheduled_purge_also_removes_old_backups(live):
    settings, *_ = live
    create_backup(settings, T0)
    runtime = HistoryRuntime("enabled", settings, clock=lambda: T0 + 8 * DAY)
    runtime.purge_once()
    assert os.listdir(settings.backup_dir) == []


# ----- restore -----

def test_restore_replays_deletions_and_revocations_made_after_the_backup(live):
    settings, connection, repository, ids = live
    backup = settings.backup_dir / create_backup(settings, T0).name
    later = T0 + DAY
    assert repository.delete_record(ids["a"].id, ids["a2"], later, later + 8 * DAY)       # one record deleted
    assert repository.revoke_session(ids["b"].id, later, later + 8 * DAY)                 # history B cleared
    connection.close()

    report = restore_backup(settings, backup, later + HOUR, apply=True)
    assert report.applied and report.replayed_live_tombstones
    assert report.replay == ReplayCounts(tombstones_copied=2, records=2, sessions=1)
    assert record_ids(settings.db_path) == [ids["a1"]]
    assert token_hashes(settings.db_path) == [token_hash("a")]
    assert mode(settings.db_path) == 0o600
    assert MESSAGE_TO_DELETE.encode() not in settings.db_path.read_bytes()    # secure_delete in the copy

    restored = HistoryRepository(open_database(settings.db_path))
    assert restored.find_active_session(token_hash("b"), later + HOUR) is None   # a copied cookie stays useless
    assert restored.tombstones() == [("record", ids["a2"]), ("session", token_hash("b"))]  # kept for next time


def test_restore_purges_what_has_expired_by_time(live):
    settings, connection, repository, ids = live
    short = repository.save_record(ids["a"].id, synthetic_record(4, retention=DAY), T0, LIMIT).record.id
    backup = settings.backup_dir / create_backup(settings, T0).name
    connection.close()
    report = restore_backup(settings, backup, T0 + 2 * DAY, apply=True)
    assert report.purged.records == 1 and short not in record_ids(settings.db_path)
    report = restore_backup(settings, backup, T0 + 31 * DAY, apply=True)
    assert report.records == 0 and report.sessions == 0
    assert record_ids(settings.db_path) == [] and token_hashes(settings.db_path) == []


def test_a_dry_run_reports_and_leaves_the_live_database_untouched(live):
    settings, connection, repository, ids = live
    backup = settings.backup_dir / create_backup(settings, T0).name
    repository.delete_record(ids["a"].id, ids["a1"], T0 + DAY, T0 + 9 * DAY)
    connection.close()
    before = settings.db_path.read_bytes()
    backup_before = backup.read_bytes()
    report = restore_backup(settings, backup, T0 + DAY)
    assert not report.applied and report.records == 2 and report.sessions == 2
    assert settings.db_path.read_bytes() == before and backup.read_bytes() == backup_before
    assert sorted(os.listdir(settings.db_path.parent)) == ["germ_lab.db"]   # no temporary copy left behind


def test_restore_refuses_a_missing_live_database_unless_the_loss_is_accepted(live):
    settings, connection, *_ , ids = live
    backup = settings.backup_dir / create_backup(settings, T0).name
    connection.close()
    for suffix in ("", "-wal", "-shm"):
        settings.db_path.with_name(settings.db_path.name + suffix).unlink(missing_ok=True)
    with pytest.raises(LifecycleError, match="live-db-lost"):
        restore_backup(settings, backup, T0 + DAY, apply=True)
    assert not settings.db_path.exists()
    report = restore_backup(settings, backup, T0 + DAY, apply=True, live_db_lost=True)
    assert report.applied and not report.replayed_live_tombstones
    assert len(record_ids(settings.db_path)) == 3 and mode(settings.db_path) == 0o600


def test_restore_removes_stale_side_files_so_old_wal_frames_are_never_applied(live):
    """The main file is lost but its -wal/-shm/-journal remain: SQLite would read them with the restored file."""
    settings, connection, *_ = live
    backup = settings.backup_dir / create_backup(settings, T0).name
    connection.close()
    settings.db_path.unlink()
    for suffix in ("-wal", "-shm", "-journal"):
        settings.db_path.with_name(settings.db_path.name + suffix).write_bytes(b"synthetic stale side file")
    restore_backup(settings, backup, T0 + DAY, apply=True, live_db_lost=True)
    assert sorted(os.listdir(settings.db_path.parent)) == ["germ_lab.db"]


@pytest.mark.parametrize("damage", ["not_sqlite", "corrupt_page"])
def test_restore_refuses_a_damaged_backup_and_changes_nothing(live, damage):
    settings, connection, *_ = live
    backup = settings.backup_dir / create_backup(settings, T0).name
    connection.close()
    if damage == "not_sqlite":
        backup.write_bytes(b"synthetic, not a database" * 100)
    else:
        data = bytearray(backup.read_bytes())
        page_size = int.from_bytes(data[16:18], "big")
        data[page_size * 2 + 8: page_size * 3] = b"\xff" * (page_size - 8)     # wreck one b-tree page
        backup.write_bytes(bytes(data))
    before = settings.db_path.read_bytes()
    with pytest.raises(LifecycleError):
        restore_backup(settings, backup, T0 + DAY, apply=True)
    assert settings.db_path.read_bytes() == before
    assert sorted(os.listdir(settings.db_path.parent)) == ["germ_lab.db"]


def test_restore_refuses_a_database_that_is_not_a_history_database(live, tmp_path):
    settings, connection, *_ = live
    connection.close()
    other = tmp_path / "other.db"
    plain = sqlite3.connect(other)
    plain.execute("CREATE TABLE notes (text TEXT)")
    plain.commit()
    plain.close()
    with pytest.raises(LifecycleError, match="not a history database"):
        restore_backup(settings, other, T0, apply=True)
    assert len(record_ids(settings.db_path)) == 3


def test_restore_refuses_a_missing_backup_file(live, tmp_path):
    settings, *_ = live
    with pytest.raises(LifecycleError, match="does not exist"):
        restore_backup(settings, tmp_path / "germ_lab-20300101T000000Z.db", T0)


def test_restore_upgrades_a_backup_made_before_the_latest_migration(tmp_path):
    settings = settings_for(tmp_path)
    open_database(settings.db_path).close()
    old = tmp_path / "old.db"
    connection = connect(old)
    migrate(connection, MIGRATIONS[:1])
    connection.close()
    restore_backup(settings, old, T0, apply=True)
    connection = connect(settings.db_path, must_exist=True)
    try:
        assert schema_version(connection) == len(MIGRATIONS)
    finally:
        connection.close()


# ----- the whole timeline with one clock (design 7.5) -----

def test_thirty_day_timeline_hidden_at_once_then_purged_then_gone_from_backups(live):
    settings, connection, repository, ids = live
    expiry = T0 + 30 * DAY
    create_backup(settings, expiry - HOUR)                    # worst case: the last backup before expiry
    assert len(repository.list_records(ids["a"].id, expiry - MINUTE, LIMIT)) == 2
    assert repository.list_records(ids["a"].id, expiry, LIMIT) == []           # hidden at once, still stored
    assert len(record_ids(settings.db_path)) == 3
    purge(settings, expiry)
    assert record_ids(settings.db_path) == [] and token_hashes(settings.db_path) == []
    assert len(os.listdir(settings.backup_dir)) == 1          # the backup lives on for its own retention ...
    purge(settings, expiry + 6 * DAY)
    assert len(os.listdir(settings.backup_dir)) == 1
    purge(settings, expiry + settings.deletion_days * DAY)
    assert os.listdir(settings.backup_dir) == []              # ... and is gone within deletion_days of expiry


# ----- configuration -----

def test_the_session_lifetime_cannot_be_shorter_than_record_retention():
    with pytest.raises(ConfigError, match="SESSION_TTL_DAYS must be at least HISTORY_RETENTION_DAYS"):
        history_settings({"SESSION_TTL_DAYS": "7", "HISTORY_RETENTION_DAYS": "30"})
    assert history_settings({"SESSION_TTL_DAYS": "30", "HISTORY_RETENTION_DAYS": "30"}).session_ttl_days == 30


@pytest.mark.parametrize("env, days", [
    ({}, 8),                                                              # 7 days of backups + the next purge
    ({"BACKUP_RETENTION_DAYS": "3", "PURGE_INTERVAL_MINUTES": "1440"}, 4),
    ({"BACKUP_RETENTION_DAYS": "1", "PURGE_INTERVAL_MINUTES": "1"}, 2),
])
def test_the_deletion_window_combines_backup_retention_and_the_purge_interval(env, days):
    assert history_settings(env).deletion_days == days


# ----- command-line scripts -----

@pytest.fixture
def script_env(live, monkeypatch):
    settings, connection, *_ = live
    for name in list(os.environ):
        if name.startswith(("HISTORY_", "GERM_LAB_", "BACKUP_RETENTION_DAYS", "PURGE_INTERVAL_MINUTES",
                            "SESSION_TTL_DAYS")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GERM_LAB_DB_PATH", str(settings.db_path))
    monkeypatch.setenv("GERM_LAB_BACKUP_DIR", str(settings.backup_dir))
    connection.close()
    return settings


def test_the_scripts_back_up_dry_run_restore_and_purge_printing_names_and_counts_only(script_env, capsys):
    assert backup_script.main([]) == 0
    printed = capsys.readouterr().out
    name = os.listdir(script_env.backup_dir)[0]
    assert f"backup created: {name}" in printed and str(script_env.backup_dir) not in printed

    assert restore_script.main([str(script_env.backup_dir / name)]) == 0
    printed = capsys.readouterr().out
    assert "dry run: live database not changed" in printed and "records=3" in printed
    assert str(script_env.backup_dir) not in printed and SYNTHETIC_MARKER not in printed

    assert purge_script.main([]) == 0
    assert capsys.readouterr().out.startswith("purged: sessions=0 records=0 tombstones=0")


def test_the_scripts_fail_with_exit_code_one_and_a_reason(script_env, capsys, monkeypatch):
    assert restore_script.main([str(script_env.backup_dir / "germ_lab-20300101T000000Z.db")]) == 1
    assert "does not exist" in capsys.readouterr().err
    monkeypatch.setenv("BACKUP_RETENTION_DAYS", "30")                    # above the approved maximum
    assert backup_script.main([]) == 1
    assert "BACKUP_RETENTION_DAYS" in capsys.readouterr().err
