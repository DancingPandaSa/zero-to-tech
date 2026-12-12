"""Settings read from environment variables.

The application reads only the process environment (os.environ). A .env file is loaded into it by the runner:
`uvicorn main:app --env-file .env` (python-dotenv, already part of uvicorn[standard]). Variables already set in the
shell win over the file. See backend/.env.example for every variable, its default and its allowed values.

Empty and missing usually mean the same thing (the default). The one exception is CORS_ORIGINS: missing means the
local development default, empty means "no cross-origin callers" (same-origin production).
"""

import math
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://localhost:3005"


# ----- Germ Detective analysis history (docs/germ-detective/history-design.md, section 8.3) -----
# At start-up (main.py lifespan) only HISTORY_ENABLED is read. The other history settings are read and validated
# only when it is true, so a mistake in them cannot affect an app that has history turned off.

BACKEND_DIR = Path(__file__).resolve().parent
_RELEASE_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
DATABASE_SUFFIXES = frozenset({".db", ".sqlite", ".sqlite3"})
# An origin is scheme://host[:port], with nothing after it: no path, no trailing slash, lowercase.
_ORIGIN_PATTERN = re.compile(r"^https?://[a-z0-9.-]+(:[0-9]{1,5})?$")
SAMESITE_VALUES = ("lax", "strict", "none")
MIN_SECRET_LENGTH = 32
MINUTES_PER_DAY = 1440


class ConfigError(ValueError):
    """An invalid setting. The message names the variable and the rule, never a secret value."""


@dataclass(frozen=True)
class HistorySettings:
    enabled: bool
    db_path: Path
    backup_dir: Path
    session_ttl_days: int
    retention_days: int
    backup_retention_days: int
    purge_interval_minutes: int
    max_records_per_session: int
    max_sessions: int
    max_body_bytes: int
    release: str | None
    # Phase 2: cookies, origins, CSRF secret and rate limits (design sections 7.2, 7.4 and 7.11).
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    public_origin: str = "http://localhost:3000"
    allowed_origins: tuple[str, ...] = ()
    secret_key: str | None = field(default=None, repr=False)   # never printed, so never logged by accident
    saves_per_hour: int = 30
    new_sessions_per_hour: int = 10
    rate_limit_max_keys: int = 10_000          # tracked client addresses per limiter (memory bound)

    @property
    def deletion_days(self) -> int:
        """Longest time until a deleted or expired analysis has left all storage the service controls: the next
        purge (PURGE_INTERVAL_MINUTES, at most one day) plus backup retention (design sections 7.5 and 7.7)."""
        return self.backup_retention_days + math.ceil(self.purge_interval_minutes / MINUTES_PER_DAY)


def _flag(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in ("true", "1", "yes"):
        return True
    if value in ("false", "0", "no"):
        return False
    raise ConfigError(f"{name} must be true or false.")


def _integer(env: Mapping[str, str], name: str, default: int, minimum: int, maximum: int) -> int:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        raise ConfigError(f"{name} must be a whole number.") from None
    if not minimum <= value <= maximum:
        raise ConfigError(f"{name} must be between {minimum} and {maximum}.")
    return value


def _path(env: Mapping[str, str], name: str, default: Path) -> Path:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    path = Path(raw.strip()).expanduser()
    # Relative paths are read from backend/, so the result does not depend on the shell's directory.
    return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


def _database_path(env: Mapping[str, str]) -> Path:
    path = _path(env, "GERM_LAB_DB_PATH", BACKEND_DIR / "var" / "germ_lab.db")
    # Only these suffixes, so .gitignore covers the file and its WAL/SHM/journal side files wherever it is.
    if path.suffix not in DATABASE_SUFFIXES:
        raise ConfigError(f"GERM_LAB_DB_PATH must end in {', '.join(sorted(DATABASE_SUFFIXES))}.")
    return path


def _origin(value: str, name: str) -> str:
    origin = value.strip()
    if not _ORIGIN_PATTERN.match(origin):
        raise ConfigError(f"{name} must be origins like https://example.org (lowercase, no path or trailing slash).")
    return origin


def cors_origins(env: Mapping[str, str] | None = None) -> list[str]:
    """Exact origins allowed to call the API from another origin (credentialed CORS).

    Missing → DEFAULT_CORS_ORIGINS; empty → none. Every entry must be an exact origin: a browser never matches
    "http://localhost:3000/" or "HTTP://LOCALHOST:3000", so those are refused here instead of failing silently.
    Raises ConfigError, which stops start-up: the CORS middleware is configured when main.py is imported.
    """
    env = os.environ if env is None else env
    return [_origin(item, "CORS_ORIGINS")
            for item in env.get("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",") if item.strip()]


def history_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Only the history switch; raises ConfigError if it is not a recognised true/false value."""
    return _flag(os.environ if env is None else env, "HISTORY_ENABLED", default=False)


def _session_settings(env: Mapping[str, str]) -> dict:
    secure = _flag(env, "COOKIE_SECURE", default=False)
    samesite = (env.get("COOKIE_SAMESITE") or "").strip().lower() or "lax"      # blank means the default
    if samesite not in SAMESITE_VALUES:
        raise ConfigError("COOKIE_SAMESITE must be lax, strict or none.")
    if samesite == "none" and not secure:
        raise ConfigError("COOKIE_SAMESITE=none requires COOKIE_SECURE=true.")   # browsers reject it otherwise
    public_origin = _origin((env.get("PUBLIC_ORIGIN") or "").strip() or "http://localhost:3000", "PUBLIC_ORIGIN")
    if secure and not public_origin.startswith("https://"):
        raise ConfigError("PUBLIC_ORIGIN must use https when COOKIE_SECURE=true.")
    cors = cors_origins(env)                    # the same parser as the CORS middleware, so the two lists agree
    secret = env.get("GERM_LAB_SECRET_KEY")
    secret = secret.strip() if secret and secret.strip() else None
    if secret is not None and not MIN_SECRET_LENGTH <= len(secret) <= 512:
        raise ConfigError(f"GERM_LAB_SECRET_KEY must be {MIN_SECRET_LENGTH}-512 characters.")
    return {
        "cookie_secure": secure,
        "cookie_samesite": samesite,
        "public_origin": public_origin,
        "allowed_origins": tuple(dict.fromkeys([public_origin, *cors])),   # ordered, without duplicates
        "secret_key": secret,
        "saves_per_hour": _integer(env, "HISTORY_SAVES_PER_HOUR", 30, 1, 10_000),
        "new_sessions_per_hour": _integer(env, "HISTORY_NEW_SESSIONS_PER_HOUR", 10, 1, 10_000),
        "rate_limit_max_keys": _integer(env, "HISTORY_RATE_LIMIT_MAX_KEYS", 10_000, 10, 1_000_000),
    }


def history_settings(env: Mapping[str, str] | None = None) -> HistorySettings:
    """Read and validate the history settings. Raises ConfigError on the first invalid value."""
    env = os.environ if env is None else env
    release = (env.get("GERM_LAB_RELEASE") or "").strip() or None
    if release is not None and not _RELEASE_PATTERN.match(release):
        raise ConfigError("GERM_LAB_RELEASE must be 1-64 letters, digits, '.', '_' or '-'.")
    session_ttl_days = _integer(env, "SESSION_TTL_DAYS", 30, 1, 365)
    retention_days = _integer(env, "HISTORY_RETENTION_DAYS", 30, 1, 365)
    if session_ttl_days < retention_days:
        # The cookie is renewed with Max-Age = SESSION_TTL_DAYS; a shorter one would lose records before they expire.
        raise ConfigError("SESSION_TTL_DAYS must be at least HISTORY_RETENTION_DAYS.")
    return HistorySettings(
        enabled=history_enabled(env),
        db_path=_database_path(env),
        backup_dir=_path(env, "GERM_LAB_BACKUP_DIR", BACKEND_DIR / "var" / "backups"),
        session_ttl_days=session_ttl_days,
        retention_days=retention_days,
        backup_retention_days=_integer(env, "BACKUP_RETENTION_DAYS", 7, 1, 7),   # approved maximum: 7 days
        purge_interval_minutes=_integer(env, "PURGE_INTERVAL_MINUTES", 60, 1, 1440),
        max_records_per_session=_integer(env, "HISTORY_MAX_RECORDS_PER_SESSION", 100, 1, 1000),
        max_sessions=_integer(env, "HISTORY_MAX_SESSIONS", 10_000, 1, 1_000_000),
        max_body_bytes=_integer(env, "HISTORY_MAX_BODY_BYTES", 16_384, 1_024, 1_048_576),
        release=release,
        **_session_settings(env),
    )
