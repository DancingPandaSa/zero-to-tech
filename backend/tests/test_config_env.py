"""Phase 3.1: configuration hardening. The .env.example template, CORS parsing, the history switch and proxy headers.

Only synthetic values are used. Environment changes go through monkeypatch, so nothing leaks into other tests.
"""

import asyncio
import os
import re
import subprocess
import sys

import pytest
from dotenv import dotenv_values           # installed with uvicorn[standard]; not a new dependency
from uvicorn.config import Config
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from config import (BACKEND_DIR, DEFAULT_CORS_ORIGINS, ConfigError, cors_origins, history_enabled,
                    history_settings)
from services.history_runtime import start_history

TEMPLATE = BACKEND_DIR / ".env.example"
UVICORN_VARIABLES = {"FORWARDED_ALLOW_IPS"}            # read by uvicorn itself, not by config.py


def template() -> dict[str, str]:
    return dict(dotenv_values(TEMPLATE))


def variables_read_by_config() -> set[str]:
    """Every NAME config.py reads: env.get("NAME"), getenv("NAME"), or a helper call like _integer(env, "NAME", …)."""
    source = (BACKEND_DIR / "config.py").read_text(encoding="utf-8")
    return set(re.findall(r'(?:env\.get\(|getenv\(|(?:_flag|_integer|_path)\([^"]*?)"([A-Z][A-Z0-9_]+)"', source))


# ----- the template -----

def test_the_template_lists_exactly_the_variables_the_backend_reads():
    read = variables_read_by_config()
    assert "GERM_LAB_SECRET_KEY" in read and "CORS_ORIGINS" in read          # the scan itself works
    assert set(template()) == read | UVICORN_VARIABLES


def test_the_template_values_are_the_built_in_defaults():
    values = template()
    assert history_settings(values) == history_settings({})
    assert cors_origins(values) == cors_origins({})


def test_the_template_is_safe_to_commit():
    values = template()
    assert values["HISTORY_ENABLED"] == "false"
    assert values["GERM_LAB_SECRET_KEY"] == ""                                 # no secret, real or example
    assert values["COOKIE_SECURE"] == "false"
    assert all(value is not None for value in values.values())                 # every line is NAME=value


def test_uvicorn_loads_the_template_and_then_trusts_no_proxy(monkeypatch):
    monkeypatch.setattr(os, "environ", {})                  # load_dotenv writes here; restored after the test
    config = Config("main:app", env_file=str(TEMPLATE))
    assert os.environ["HISTORY_ENABLED"] == "false"
    assert config.forwarded_allow_ips == ""


def test_a_shell_variable_wins_over_the_env_file(monkeypatch):
    monkeypatch.setattr(os, "environ", {"HISTORY_SAVES_PER_HOUR": "5"})
    Config("main:app", env_file=str(TEMPLATE))
    assert os.environ["HISTORY_SAVES_PER_HOUR"] == "5"                         # the file's 30 did not override it


# ----- empty versus missing -----

@pytest.mark.parametrize("name", ["SESSION_TTL_DAYS", "COOKIE_SAMESITE", "PUBLIC_ORIGIN", "GERM_LAB_DB_PATH",
                                  "COOKIE_SECURE", "HISTORY_SAVES_PER_HOUR"])
def test_an_empty_history_value_means_the_default(name):
    assert history_settings({name: ""}) == history_settings({}) == history_settings({name: "   "})


def test_an_empty_secret_or_release_means_none():
    settings = history_settings({"GERM_LAB_SECRET_KEY": "", "GERM_LAB_RELEASE": " "})
    assert settings.secret_key is None and settings.release is None


def test_cors_origins_missing_means_the_default_but_empty_means_none():
    assert cors_origins({}) == DEFAULT_CORS_ORIGINS.split(",")
    assert cors_origins({"CORS_ORIGINS": ""}) == []
    assert cors_origins({"CORS_ORIGINS": " , "}) == []


# ----- CORS parsing: one rule for the middleware and for history -----

def test_cors_origins_accepts_exact_origins_and_trims_spaces():
    raw = " https://germlab.example , http://localhost:3000,http://127.0.0.1:8080 "
    assert cors_origins({"CORS_ORIGINS": raw}) == ["https://germlab.example", "http://localhost:3000",
                                                   "http://127.0.0.1:8080"]


@pytest.mark.parametrize("bad", ["http://localhost:3000/", "HTTP://LOCALHOST:3000", "http://localhost:3000/app",
                                 "*", "null", "localhost:3000", "ftp://example.org"])
def test_cors_origins_refuses_values_a_browser_would_never_match(bad):
    with pytest.raises(ConfigError, match="CORS_ORIGINS") as error:
        cors_origins({"CORS_ORIGINS": f"http://localhost:3000,{bad}"})
    assert bad not in str(error.value) or bad in ("*", "null")                # never echoes the value back


def test_history_uses_the_same_cors_list_as_the_middleware():
    env = {"CORS_ORIGINS": "https://a.example,https://b.example", "PUBLIC_ORIGIN": "https://a.example"}
    assert history_settings(env).allowed_origins == tuple(cors_origins(env))


def test_an_invalid_cors_origin_stops_the_server_at_start_up():
    environment = {**os.environ, "CORS_ORIGINS": "http://localhost:3000/"}
    result = subprocess.run([sys.executable, "-c", "import main"], cwd=BACKEND_DIR, env=environment,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode != 0
    assert "ConfigError: CORS_ORIGINS must be origins" in result.stderr


# ----- the history switch -----

@pytest.mark.parametrize(("raw", "expected"), [(None, False), ("", False), ("false", False), ("0", False),
                                               ("TRUE", True), (" yes ", True), ("1", True)])
def test_history_enabled_reads_only_the_switch(raw, expected):
    env = {} if raw is None else {"HISTORY_ENABLED": raw}
    assert history_enabled({**env, "SESSION_TTL_DAYS": "not-a-number"}) is expected


def test_disabled_history_ignores_mistakes_in_other_history_settings(tmp_path):
    database = tmp_path / "never.db"
    runtime = start_history({"SESSION_TTL_DAYS": "0", "GERM_LAB_DB_PATH": str(database),
                             "COOKIE_SAMESITE": "sideways"})
    assert runtime.status == "disabled" and runtime.settings is None
    assert not database.exists()


def test_an_unrecognised_switch_value_makes_history_unavailable():
    assert start_history({"HISTORY_ENABLED": "maybe"}).status == "unavailable"


def test_enabled_history_still_validates_every_setting(tmp_path):
    runtime = start_history({"HISTORY_ENABLED": "true", "SESSION_TTL_DAYS": "0",
                             "GERM_LAB_DB_PATH": str(tmp_path / "history.db")})
    assert runtime.status == "unavailable" and not (tmp_path / "history.db").exists()


# ----- proxy headers: what uvicorn does before the app sees the request -----

def _client_seen(trusted_hosts: str, peer: str, forwarded_for: str) -> str:
    """Run uvicorn's ProxyHeadersMiddleware on one request; return the client address the app receives."""
    seen = {}

    async def app(scope, receive, send):
        seen["client"] = scope["client"][0]

    scope = {"type": "http", "client": (peer, 50000), "headers": [(b"x-forwarded-for", forwarded_for.encode())]}
    asyncio.run(ProxyHeadersMiddleware(app, trusted_hosts=trusted_hosts)(scope, None, None))
    return seen["client"]


def test_uvicorn_default_trusts_forwarded_headers_from_this_machine(monkeypatch):
    # The documented default: proxy headers are on and loopback is trusted (FORWARDED_ALLOW_IPS missing).
    monkeypatch.delenv("FORWARDED_ALLOW_IPS", raising=False)
    trusted = Config("main:app").forwarded_allow_ips
    assert _client_seen(trusted, "127.0.0.1", "198.51.100.7") == "198.51.100.7"


@pytest.mark.parametrize("trusted", ["", "192.0.2.10"])
def test_an_untrusted_peer_cannot_change_its_address(trusted):
    # The template's empty value, or a named proxy: a direct client keeps its real address.
    assert _client_seen(trusted, "127.0.0.1", "198.51.100.7") == "127.0.0.1"
    assert _client_seen(trusted, "203.0.113.5", "198.51.100.7") == "203.0.113.5"


def test_a_named_proxy_is_trusted_for_its_visitors():
    assert _client_seen("192.0.2.10", "192.0.2.10", "198.51.100.7") == "198.51.100.7"
