"""Phase 2: session tokens, hashing, CSRF (HMAC), origin checks, cookie attributes, sliding expiry, revocation.

Synthetic only: tokens are generated in the test, secrets are obvious test strings, times are in 2030.
"""

import hashlib
import hmac
import logging
from dataclasses import replace
from datetime import timedelta

import pytest

from config import history_settings
from repositories.history_db import open_database
from repositories.history_repository import HistoryRepository
from services import session_service
from services.session_service import (
    COOKIE_NAME, COOKIE_PATH, CookiePolicy, SecretKeyMissing, SessionLimitReached, SessionService,
    csrf_matches, derive_csrf, hash_token, new_token, origin_allowed, resolve_secret,
)
from tests.history_support import DAY, T0

SECRET = b"synthetic-test-secret-0123456789abcdef"    # 38 bytes, test only
OTHER_SECRET = b"another-synthetic-secret-0123456789xyz"
HOUR = timedelta(hours=1)


@pytest.fixture
def db(tmp_path):
    connection = open_database(tmp_path / "history.db")
    yield connection
    connection.close()


@pytest.fixture
def settings():
    return history_settings({"HISTORY_MAX_SESSIONS": "3"})


@pytest.fixture
def service(db, settings):
    return SessionService(HistoryRepository(db), settings, SECRET)


# ----- tokens and hashing -----

def test_tokens_are_43_url_safe_characters_and_unique():
    tokens = {new_token() for _ in range(1000)}
    assert len(tokens) == 1000
    assert all(session_service.TOKEN_PATTERN.match(token) for token in tokens)


def test_hash_is_plain_sha256_of_the_token():
    token = "A" * 43                                        # a fixed, obviously fake token
    assert hash_token(token) == hashlib.sha256(token.encode()).hexdigest()
    assert len(hash_token(token)) == 64


@pytest.mark.parametrize("value", [None, "", "A" * 42, "A" * 44, "A" * 42 + "!", 12345, b"A" * 43, "Á" * 43])
def test_anything_that_is_not_one_of_our_tokens_has_no_hash(value):
    assert hash_token(value) is None


def test_the_database_stores_the_hash_never_the_token(service, db, tmp_path):
    started = service.start(T0)
    stored = db.execute("SELECT token_hash FROM sessions").fetchone()[0]
    assert stored == hashlib.sha256(started.token.encode()).hexdigest()
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    assert started.token.encode() not in (tmp_path / "history.db").read_bytes()


def test_token_and_hash_are_hidden_from_repr(service):
    started = service.start(T0)
    text = repr(started)
    assert started.token not in text and started.session.token_hash not in text


# ----- CSRF -----

def test_csrf_known_answer():
    """Recompute by hand: HMAC-SHA256 with key SECRET over b"csrf:v1:" + the token hash, as hex."""
    token_hash = hashlib.sha256(b"A" * 43).hexdigest()
    expected = hmac.new(SECRET, b"csrf:v1:" + token_hash.encode(), hashlib.sha256).hexdigest()
    assert derive_csrf(SECRET, token_hash) == expected


def test_csrf_is_stable_per_session_so_it_survives_a_page_reload(service):
    started = service.start(T0)
    after_reload = service.resolve(started.token, T0 + HOUR)   # the browser sends the cookie again
    assert service.csrf_token(after_reload) == service.csrf_token(started.session)


def test_csrf_differs_between_sessions_and_secrets(service, db, settings):
    a, b = service.start(T0).session, service.start(T0).session
    assert service.csrf_token(a) != service.csrf_token(b)
    rotated = SessionService(HistoryRepository(db), settings, OTHER_SECRET)
    assert rotated.csrf_token(a) != service.csrf_token(a)
    assert rotated.csrf_valid(a, service.csrf_token(a)) is False   # rotating the secret invalidates old tokens


def test_csrf_check_accepts_only_the_exact_token(service):
    session = service.start(T0).session
    good = service.csrf_token(session)
    assert service.csrf_valid(session, good) is True
    for bad in (None, "", good.upper(), good[:-1], good + "0", good[:-1] + ("0" if good[-1] != "0" else "1"), 123):
        assert service.csrf_valid(session, bad) is False


def test_another_sessions_csrf_token_is_rejected(service):
    a, b = service.start(T0).session, service.start(T0).session
    assert service.csrf_valid(a, service.csrf_token(b)) is False


def test_csrf_comparison_is_constant_time(monkeypatch):
    calls = []
    real = hmac.compare_digest
    monkeypatch.setattr(session_service.hmac, "compare_digest", lambda x, y: calls.append(1) or real(x, y))
    token_hash = hashlib.sha256(b"A" * 43).hexdigest()
    csrf_matches(SECRET, token_hash, derive_csrf(SECRET, token_hash))
    assert calls == [1]


def test_csrf_dies_with_the_session(service):
    started = service.start(T0)
    assert service.revoke(started.session, T0) is True
    assert service.resolve(started.token, T0) is None          # no session, so no token to check against


# ----- origins -----

@pytest.mark.parametrize(("origin", "allowed"), [
    ("http://localhost:3000", True),
    ("http://localhost:3005", True),
    ("https://localhost:3000", False),      # scheme differs
    ("http://localhost:3001", False),       # port differs
    ("http://localhost:3000/", False),      # an origin never ends with a slash
    ("HTTP://LOCALHOST:3000", False),       # exact match only
    ("http://evil.example", False),
    ("null", False),                        # sandboxed pages and some redirects send "null"
    ("", False),
    (None, False),                          # header missing
])
def test_origin_check_is_an_exact_allowlist(service, origin, allowed):
    assert service.origin_valid(origin) is allowed


def test_origin_allowed_never_matches_substrings():
    assert origin_allowed("https://site.example.evil", ("https://site.example",)) is False


# ----- cookie attributes -----

def test_cookie_attributes_for_development_and_production():
    development = CookiePolicy.from_settings(history_settings({}))
    attributes = development.set_attributes("A" * 43)
    assert attributes == {"key": COOKIE_NAME, "value": "A" * 43, "max_age": 30 * 86_400, "path": COOKIE_PATH,
                          "secure": False, "httponly": True, "samesite": "lax"}
    production = CookiePolicy.from_settings(history_settings({
        "COOKIE_SECURE": "true", "PUBLIC_ORIGIN": "https://germlab.example", "CORS_ORIGINS": "",
        "GERM_LAB_SECRET_KEY": SECRET.decode()}))
    assert production.set_attributes("A" * 43)["secure"] is True
    assert production.clear_attributes() == {"key": COOKIE_NAME, "path": COOKIE_PATH, "secure": True,
                                             "httponly": True, "samesite": "lax"}


# ----- sessions: start, resolve, expiry, sliding, revocation, cap -----

def test_start_and_resolve(service):
    started = service.start(T0)
    found = service.resolve(started.token, T0 + DAY)
    assert found.row == started.session.row
    assert found.row.expires_at == T0 + 30 * DAY


@pytest.mark.parametrize("cookie", [None, "", "garbage", "A" * 43])
def test_missing_malformed_or_unknown_cookies_resolve_to_no_session(service, cookie):
    service.start(T0)
    assert service.resolve(cookie, T0) is None


def test_expired_sessions_resolve_to_no_session(service):
    started = service.start(T0)
    assert service.resolve(started.token, T0 + 30 * DAY) is None


def test_sliding_expiry_writes_at_most_once_an_hour(service):
    started = service.start(T0)
    assert service.touch(started.session, T0 + 30 * timedelta(minutes=1)) is False   # too soon
    assert service.touch(started.session, T0 + 2 * HOUR) is True
    session = service.resolve(started.token, T0 + 2 * HOUR)
    assert session.row.expires_at == T0 + 2 * HOUR + 30 * DAY
    assert session.row.last_seen_at == T0 + 2 * HOUR


def test_an_active_session_never_expires_before_its_last_use_plus_30_days(service):
    started = service.start(T0)
    session = started.session
    for day in range(1, 60, 7):                      # used once a week for two months
        now = T0 + day * DAY
        session = service.resolve(started.token, now)
        assert session is not None
        service.touch(session, now)
    assert service.resolve(started.token, T0 + 57 * DAY + 29 * DAY) is not None


def test_revocation_leaves_a_tombstone_that_outlives_the_backups(service, db):
    started = service.start(T0)
    service.revoke(started.session, T0)
    row = db.execute("SELECT kind, ref, purge_after FROM deletion_tombstones").fetchone()
    assert (row["kind"], row["ref"]) == ("session", started.session.token_hash)
    assert row["purge_after"] == "2030-01-09T09:00:00.000000Z"    # T0 + 7 days backup retention + 1 day
    assert service.revoke(started.session, T0) is False


def test_the_session_cap_is_enforced(service):
    for _ in range(3):
        service.start(T0)
    with pytest.raises(SessionLimitReached):
        service.start(T0)


# ----- secret key -----

def test_production_without_a_secret_fails_closed():
    production = history_settings({"COOKIE_SECURE": "true", "PUBLIC_ORIGIN": "https://germlab.example"})
    with pytest.raises(SecretKeyMissing):
        resolve_secret(production)


def test_development_without_a_secret_uses_a_random_one_and_says_so(caplog):
    caplog.set_level(logging.WARNING, logger="germ_lab.history.session")
    first, second = resolve_secret(history_settings({})), resolve_secret(history_settings({}))
    assert len(first) == 32 and first != second
    assert "status=ephemeral" in caplog.text


def test_a_configured_secret_is_used_as_given():
    assert resolve_secret(history_settings({"GERM_LAB_SECRET_KEY": SECRET.decode()})) == SECRET


def test_short_secrets_are_rejected_by_the_service(db, settings):
    with pytest.raises(ValueError, match="32 bytes"):
        SessionService(HistoryRepository(db), settings, b"short")


# ----- logging -----

def test_logs_never_contain_tokens_hashes_or_csrf_tokens(service, caplog):
    caplog.set_level(logging.DEBUG)
    started = service.start(T0)
    csrf = service.csrf_token(started.session)
    service.resolve(started.token, T0)
    service.revoke(started.session, T0)
    for secret_value in (started.token, started.session.token_hash, csrf):
        assert secret_value not in caplog.text
    assert "stage=session_start status=ok" in caplog.text
