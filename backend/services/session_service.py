"""Anonymous history sessions: tokens, hashing, CSRF, origin checks, sliding expiry and revocation.

Input : the raw cookie value, CSRF header and Origin header as plain strings (the router passes them in Phase 3),
        a HistoryRepository, validated HistorySettings and the current time.
Process: the cookie holds a random token; the database holds only its SHA-256 hash; the CSRF token is an HMAC
         of that hash, so it can be recomputed after a page reload without being stored (design section 7.4).
Output : ActiveSession / NewSession values and booleans. Nothing here reads HTTP objects or sets cookies.

Never log a token, a token hash or a CSRF token: this module logs only counts and outcomes.
Design: docs/germ-detective/history-design.md, sections 7.2-7.5. Phase 2: not used by any endpoint yet.
"""

import hashlib
import hmac
import logging
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from config import HistorySettings
from repositories.history_repository import HistoryRepository, SessionRow

logger = logging.getLogger("germ_lab.history.session")

TOKEN_BYTES = 32                                   # 256 bits of randomness
TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")  # token_urlsafe(32) is always 43 characters
CSRF_PATTERN = re.compile(r"^[0-9a-f]{64}$")
CSRF_CONTEXT = b"csrf:v1:"                         # versioned, so the derivation can change later
TOUCH_INTERVAL = timedelta(hours=1)                # sliding expiry writes at most once an hour
COOKIE_NAME = "gl_session"
COOKIE_PATH = "/api/history"


class SessionLimitReached(Exception):
    """The configured maximum number of active sessions has been reached."""


class SecretKeyMissing(Exception):
    """COOKIE_SECURE=true (production) but no GERM_LAB_SECRET_KEY: history must stay unavailable."""


# ----- primitives (pure functions, easy to try in a Python shell) -----

def new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: object) -> str | None:
    """SHA-256 hex of a well-formed token, or None for anything that is not one of our tokens."""
    if not isinstance(token, str) or not TOKEN_PATTERN.match(token):
        return None
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def derive_csrf(secret: bytes, token_hash: str) -> str:
    """HMAC-SHA256(secret, "csrf:v1:" + token_hash) as hex. Same inputs, same token: no storage needed."""
    return hmac.new(secret, CSRF_CONTEXT + token_hash.encode("ascii"), hashlib.sha256).hexdigest()


def csrf_matches(secret: bytes, token_hash: str, candidate: object) -> bool:
    if not isinstance(candidate, str) or not CSRF_PATTERN.match(candidate):
        return False
    # compare_digest takes the same time wherever the first difference is, so timing reveals nothing.
    return hmac.compare_digest(derive_csrf(secret, token_hash), candidate)


def origin_allowed(origin: object, allowed: tuple[str, ...]) -> bool:
    """Exact match against the configured origins. A missing Origin, or the opaque "null", is refused."""
    return isinstance(origin, str) and origin != "null" and origin in allowed


def resolve_secret(settings: HistorySettings) -> bytes:
    """The configured secret; in development only, a random one for this process (with a warning)."""
    if settings.secret_key is not None:
        return settings.secret_key.encode("utf-8")
    if settings.cookie_secure:
        raise SecretKeyMissing("GERM_LAB_SECRET_KEY is required when COOKIE_SECURE=true")
    logger.warning("stage=secret status=ephemeral reason=GERM_LAB_SECRET_KEY unset; CSRF tokens reset on restart")
    return secrets.token_bytes(32)


# ----- cookie attributes (applied by the router in Phase 3) -----

@dataclass(frozen=True)
class CookiePolicy:
    secure: bool
    samesite: str
    max_age: int
    name: str = COOKIE_NAME
    path: str = COOKIE_PATH

    @classmethod
    def from_settings(cls, settings: HistorySettings) -> "CookiePolicy":
        return cls(secure=settings.cookie_secure, samesite=settings.cookie_samesite,
                   max_age=settings.session_ttl_days * 86_400)

    def set_attributes(self, token: str) -> dict:
        """Keyword arguments for Starlette's Response.set_cookie."""
        return {"key": self.name, "value": token, "max_age": self.max_age, "path": self.path,
                "secure": self.secure, "httponly": True, "samesite": self.samesite}

    def clear_attributes(self) -> dict:
        """Keyword arguments for Response.delete_cookie: same name, path and flags, so the browser matches it."""
        return {"key": self.name, "path": self.path, "secure": self.secure, "httponly": True,
                "samesite": self.samesite}


# ----- sessions -----

@dataclass(frozen=True)
class ActiveSession:
    row: SessionRow
    token_hash: str = field(repr=False)            # kept for CSRF; hidden from repr so it is never logged


@dataclass(frozen=True)
class NewSession:
    session: ActiveSession
    token: str = field(repr=False)                 # the only time the raw token exists: to put in the cookie


class SessionService:
    def __init__(self, repository: HistoryRepository, settings: HistorySettings, secret: bytes):
        if len(secret) < 32:
            raise ValueError("the CSRF secret must be at least 32 bytes")
        self._repository = repository
        self._settings = settings
        self._secret = secret
        self._ttl = timedelta(days=settings.session_ttl_days)

    def start(self, now: datetime) -> NewSession:
        """Create a session (lazily, on the first save). Raises SessionLimitReached at the cap."""
        token = new_token()
        token_hash = hash_token(token)
        row = self._repository.create_session(token_hash, now, now + self._ttl, max_sessions=self._settings.max_sessions)
        if row is None:
            logger.warning("stage=session_start status=rejected reason=max_sessions")
            raise SessionLimitReached()
        logger.info("stage=session_start status=ok")
        return NewSession(ActiveSession(row, token_hash), token)

    def resolve(self, cookie_value: object, now: datetime) -> ActiveSession | None:
        """The active session for a cookie value; None if absent, malformed, unknown, expired or revoked."""
        token_hash = hash_token(cookie_value)
        if token_hash is None:
            return None
        row = self._repository.find_active_session(token_hash, now)
        return ActiveSession(row, token_hash) if row else None

    def touch(self, session: ActiveSession, now: datetime) -> bool:
        """Sliding expiry. Returns True when the session was extended, meaning the cookie should be re-sent."""
        if now - session.row.last_seen_at < TOUCH_INTERVAL:
            return False
        return self._repository.extend_session(session.row.id, now, now + self._ttl)

    def revoke(self, session: ActiveSession, now: datetime) -> bool:
        """Clear history: delete the session and its records, and leave a revocation tombstone that outlives
        the backups (backup retention + 1 day), so a restore cannot bring the session back (section 7.7)."""
        purge_after = now + timedelta(days=self._settings.backup_retention_days + 1)
        revoked = self._repository.revoke_session(session.row.id, now, purge_after)
        logger.info("stage=session_revoke status=%s", "ok" if revoked else "not_found")
        return revoked

    def csrf_token(self, session: ActiveSession) -> str:
        return derive_csrf(self._secret, session.token_hash)

    def csrf_valid(self, session: ActiveSession, candidate: object) -> bool:
        return csrf_matches(self._secret, session.token_hash, candidate)

    def origin_valid(self, origin: object) -> bool:
        return origin_allowed(origin, self._settings.allowed_origins)
