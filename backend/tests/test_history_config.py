"""Phase 1: history settings (config.history_settings) and the .gitignore rules for every database location."""

import shutil
import subprocess
from pathlib import Path

import pytest

from config import BACKEND_DIR, ConfigError, history_settings

REPOSITORY_ROOT = BACKEND_DIR.parent


def test_defaults_are_the_approved_values():
    settings = history_settings({})
    assert settings.enabled is False                      # history stays off until it is explicitly enabled
    assert settings.db_path == BACKEND_DIR / "var" / "germ_lab.db"
    assert settings.backup_dir == BACKEND_DIR / "var" / "backups"
    assert (settings.session_ttl_days, settings.retention_days, settings.backup_retention_days) == (30, 30, 7)
    assert settings.purge_interval_minutes == 60
    assert (settings.max_records_per_session, settings.max_sessions, settings.max_body_bytes) == (100, 10_000, 16_384)
    assert settings.release is None


def test_every_value_can_be_configured():
    settings = history_settings({
        "HISTORY_ENABLED": "true", "GERM_LAB_DB_PATH": "/data/germ_lab.sqlite3", "GERM_LAB_BACKUP_DIR": "/data/backups",
        "SESSION_TTL_DAYS": "14", "HISTORY_RETENTION_DAYS": "10", "BACKUP_RETENTION_DAYS": "3",
        "PURGE_INTERVAL_MINUTES": "15", "HISTORY_MAX_RECORDS_PER_SESSION": "50", "HISTORY_MAX_SESSIONS": "500",
        "HISTORY_MAX_BODY_BYTES": "8192", "GERM_LAB_RELEASE": "1df556e",
    })
    assert settings.enabled is True
    assert settings.db_path == Path("/data/germ_lab.sqlite3")
    assert settings.backup_dir == Path("/data/backups")
    assert (settings.session_ttl_days, settings.retention_days, settings.backup_retention_days) == (14, 10, 3)
    assert (settings.purge_interval_minutes, settings.max_records_per_session) == (15, 50)
    assert (settings.max_sessions, settings.max_body_bytes, settings.release) == (500, 8192, "1df556e")


def test_relative_paths_are_resolved_from_backend_not_the_current_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = history_settings({"GERM_LAB_DB_PATH": "var/custom.db", "GERM_LAB_BACKUP_DIR": "var/b"})
    assert settings.db_path == BACKEND_DIR / "var" / "custom.db"
    assert settings.backup_dir == BACKEND_DIR / "var" / "b"


@pytest.mark.parametrize("name", ["history.txt", "history", "history.db.bak", "history.json"])
def test_database_paths_must_use_an_ignored_sqlite_suffix(name):
    with pytest.raises(ConfigError, match="GERM_LAB_DB_PATH"):
        history_settings({"GERM_LAB_DB_PATH": f"/data/{name}"})


@pytest.mark.parametrize(("name", "value"), [
    ("SESSION_TTL_DAYS", "0"), ("SESSION_TTL_DAYS", "abc"), ("HISTORY_RETENTION_DAYS", "-1"),
    ("BACKUP_RETENTION_DAYS", "8"),                         # approved maximum is 7 days
    ("PURGE_INTERVAL_MINUTES", "0"), ("HISTORY_MAX_RECORDS_PER_SESSION", "0"),
    ("HISTORY_MAX_SESSIONS", "1.5"), ("HISTORY_MAX_BODY_BYTES", "100"), ("HISTORY_ENABLED", "maybe"),
])
def test_invalid_values_are_rejected_with_the_variable_name(name, value):
    with pytest.raises(ConfigError, match=name):
        history_settings({name: value})


def test_error_messages_never_repeat_the_supplied_value():
    with pytest.raises(ConfigError) as caught:
        history_settings({"SESSION_TTL_DAYS": "synthetic-secret-value"})
    assert "synthetic-secret-value" not in str(caught.value)


@pytest.mark.parametrize("release", ["has space", "a" * 65, "semi;colon"])
def test_release_identifier_is_restricted(release):
    with pytest.raises(ConfigError, match="GERM_LAB_RELEASE"):
        history_settings({"GERM_LAB_RELEASE": release})


@pytest.mark.skipif(shutil.which("git") is None or not (REPOSITORY_ROOT / ".git").exists(),
                    reason="needs git and the repository checkout")
@pytest.mark.parametrize("path", [
    "backend/var/germ_lab.db", "backend/var/germ_lab.db-wal", "backend/var/germ_lab.db-shm",
    "backend/var/germ_lab.db-journal", "backend/var/backups/germ_lab-20300101T000000Z.db",
    "backend/somewhere/custom.sqlite3", "backend/somewhere/custom.sqlite3-wal",
    "elsewhere/custom.sqlite", "elsewhere/custom.sqlite-shm", "elsewhere/backups/notes.txt",
])
def test_database_and_backup_files_are_ignored_by_git(path):
    result = subprocess.run(["git", "check-ignore", "--quiet", "--no-index", path], cwd=REPOSITORY_ROOT)
    assert result.returncode == 0, f"{path} is not ignored"


# ----- Phase 2: cookies, origins, secret and rate limits -----

SYNTHETIC_SECRET = "synthetic-test-secret-0123456789abcdef"


def test_session_defaults_are_safe_for_local_development():
    settings = history_settings({})
    assert (settings.cookie_secure, settings.cookie_samesite) == (False, "lax")
    assert settings.public_origin == "http://localhost:3000"
    assert settings.allowed_origins == ("http://localhost:3000", "http://localhost:3005")   # PUBLIC_ORIGIN + CORS
    assert settings.secret_key is None
    assert (settings.saves_per_hour, settings.new_sessions_per_hour) == (30, 10)


def test_production_settings():
    settings = history_settings({
        "COOKIE_SECURE": "true", "COOKIE_SAMESITE": "Strict", "PUBLIC_ORIGIN": "https://germlab.example",
        "CORS_ORIGINS": "https://app.germlab.example, https://germlab.example", "GERM_LAB_SECRET_KEY": SYNTHETIC_SECRET,
        "HISTORY_SAVES_PER_HOUR": "5", "HISTORY_NEW_SESSIONS_PER_HOUR": "2",
    })
    assert (settings.cookie_secure, settings.cookie_samesite) == (True, "strict")
    assert settings.allowed_origins == ("https://germlab.example", "https://app.germlab.example")   # no duplicate
    assert settings.secret_key == SYNTHETIC_SECRET
    assert (settings.saves_per_hour, settings.new_sessions_per_hour) == (5, 2)


@pytest.mark.parametrize(("env", "message"), [
    ({"COOKIE_SAMESITE": "sometimes"}, "COOKIE_SAMESITE"),
    ({"COOKIE_SAMESITE": "none"}, "requires COOKIE_SECURE"),
    ({"COOKIE_SECURE": "true", "PUBLIC_ORIGIN": "http://germlab.example"}, "https"),
    ({"PUBLIC_ORIGIN": "https://germlab.example/"}, "PUBLIC_ORIGIN"),
    ({"PUBLIC_ORIGIN": "https://germlab.example/path"}, "PUBLIC_ORIGIN"),
    ({"PUBLIC_ORIGIN": "germlab.example"}, "PUBLIC_ORIGIN"),
    ({"CORS_ORIGINS": "*"}, "CORS_ORIGINS"),
    ({"GERM_LAB_SECRET_KEY": "too-short"}, "GERM_LAB_SECRET_KEY"),
    ({"HISTORY_SAVES_PER_HOUR": "0"}, "HISTORY_SAVES_PER_HOUR"),
])
def test_invalid_session_settings_are_rejected(env, message):
    with pytest.raises(ConfigError, match=message):
        history_settings(env)


def test_the_secret_never_appears_in_errors_or_in_the_settings_repr():
    with pytest.raises(ConfigError) as caught:
        history_settings({"GERM_LAB_SECRET_KEY": "short-synthetic"})
    assert "short-synthetic" not in str(caught.value)
    assert SYNTHETIC_SECRET not in repr(history_settings({"GERM_LAB_SECRET_KEY": SYNTHETIC_SECRET}))
