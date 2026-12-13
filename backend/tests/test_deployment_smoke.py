"""Smoke test: direct vs public History expectations, no skips, and actionable transport failures.

Content checks run against the real application in-process (FastAPI TestClient); transport failures run
against a local stub HTTP server on an ephemeral port. GET only; no user text is ever sent.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket
import threading
import time

import pytest
from fastapi.testclient import TestClient

from deployment import smoke
from deployment._common import EXIT_FAIL, EXIT_OK, EXIT_USAGE, REPO_ROOT, UsageError
from main import app
from repositories import research_lab_repository as repository
from tests.deployment_support import Capture


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("HISTORY_ENABLED", raising=False)
    with TestClient(app) as test_client:
        yield test_client


def app_fetch(client, seen=None):
    def fetch(path):
        if seen is not None:
            seen.append(path)
        reply = client.get(path)
        try:
            body = reply.json()
        except ValueError:
            return smoke.Response(reply.status_code, malformed=True)
        return smoke.Response(reply.status_code, body)
    return fetch


def behind_nginx(fetch):
    """What the production proxy does: /api/history is answered with 403 and never reaches the backend."""
    return lambda path: smoke.Response(403, malformed=True) if path.startswith("/api/history") else fetch(path)


def run(fetch, mode, content=False):
    capture = Capture("smoke", REPO_ROOT)
    code = smoke.run("http://127.0.0.1:8000", mode, content, REPO_ROOT, capture.log, fetch=fetch)
    return code, capture


def failed(capture):
    return [line.split("check=")[1].split(" status=")[0].strip('"') for line in capture.lines
            if "status=FAIL" in line and "stage=check" in line]


def test_direct_mode_passes_against_the_real_app(client):
    seen = []
    code, out = run(app_fetch(client, seen), "direct", content=True)
    assert code == EXIT_OK, out.text
    assert "passed=15 total=15 planned=15" in out.text and "scope=direct-backend" in out.text
    assert "backend 200 status=disabled" in out.text
    assert not any("symptom" in path and "text" in path for path in seen)   # no user text in any request


def test_public_mode_expects_the_proxy_403(client):
    code, out = run(behind_nginx(app_fetch(client)), "public", content=True)
    assert code == EXIT_OK, out.text
    assert "proxy 403" in out.text and "not external browser acceptance" in out.text


def test_public_mode_fails_when_history_reaches_the_backend(client):
    code, out = run(app_fetch(client), "public")
    assert code == EXIT_FAIL and failed(out) == ["history blocked"]
    assert "Nginx /api/history rule appears to be missing" in out.text


def test_direct_mode_fails_on_a_403(client):
    code, out = run(behind_nginx(app_fetch(client)), "direct")
    assert code == EXIT_FAIL and failed(out) == ["history disabled"]


def test_missing_benchmark_fails_catalog_anchor_and_anomaly(client, monkeypatch):
    def unavailable():
        raise FileNotFoundError("benchmark missing (test)")
    monkeypatch.setattr(repository, "benchmark", unavailable)
    monkeypatch.setattr(repository, "benchmark_provenance", unavailable)
    code, out = run(app_fetch(client), "direct", content=True)
    assert code == EXIT_FAIL
    assert {"catalog available", "anomaly"} <= set(failed(out))
    assert all(name in failed(out) for name in [f"content {s}/{c}" for s, c in smoke.CONTENT_CASES])
    assert "SKIP" not in out.text


def test_untrusted_benchmark_manifest_fails_the_anchor_check(client, monkeypatch):
    real = repository.benchmark_provenance
    monkeypatch.setattr(repository, "benchmark_provenance",
                        lambda: [{**p, "sha256": "0" * 64} if p["artifact"].endswith("manifest.json") else p for p in real()])
    code, out = run(app_fetch(client), "direct")
    assert code == EXIT_FAIL and "benchmark anchor" in failed(out)


@pytest.mark.parametrize("response, reason", [
    (smoke.Response(None, error="connection failed (ConnectionRefusedError: refused)"), "connection failed"),
    (smoke.Response(200, malformed=True), "not valid JSON"),
    (smoke.Response(503, {"detail": "x"}), "HTTP 503"),
    (smoke.Response(200, {"unexpected": "shape"}), "unexpected response (KeyError"),
])
def test_bad_responses_fail_every_check_with_a_reason(response, reason):
    code, out = run(lambda path: response, "direct")
    assert code == EXIT_FAIL and len(failed(out)) == smoke.BASE_CHECKS
    assert reason in out.text and "passed=0" in out.text


@pytest.mark.parametrize("base", ["http://host/api", "http://host/?q=1", "ftp://host", "http://u:p@host", "host:8000"])
def test_base_url_must_be_an_origin(base):
    with pytest.raises(UsageError):
        smoke.validate_base(base)
    assert smoke.main([base, "--mode", "direct"]) == EXIT_USAGE


# --- transport layer against a local stub server -----------------------------------------------------

class Stub(BaseHTTPRequestHandler):
    routes = {}
    methods = []

    def do_GET(self):
        Stub.methods.append(self.command)
        status, body, delay = Stub.routes.get(self.path.split("?")[0], (404, b'{"detail":"Not Found"}', 0))
        time.sleep(delay)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def stub():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    Stub.routes, Stub.methods = {}, []
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_http_get_reports_status_json_and_malformed_bodies(stub):
    Stub.routes = {"/ok": (200, b'{"a": 1}', 0), "/bad": (200, b"<html>", 0), "/err": (500, b'{"e": 1}', 0)}
    assert smoke.http_get(stub, "/ok", 5, "r" * 32) == smoke.Response(200, {"a": 1})
    assert smoke.http_get(stub, "/bad", 5, "r" * 32) == smoke.Response(200, malformed=True)
    assert smoke.http_get(stub, "/err", 5, "r" * 32) == smoke.Response(500, {"e": 1})
    assert Stub.methods == ["GET", "GET", "GET"]


def test_http_get_timeout_is_a_connection_failure(stub):
    Stub.routes = {"/slow": (200, b"{}", 1.5)}
    response = smoke.http_get(stub, "/slow", 0.3, "r" * 32)
    assert response.status is None and "connection failed" in response.error


def test_http_get_refused_connection_is_reported():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    response = smoke.http_get(f"http://127.0.0.1:{port}", "/", 2, "r" * 32)
    assert response.status is None and "connection failed" in response.error


def test_cli_against_an_unreachable_backend_fails_actionably(capsys):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    assert smoke.main([f"http://127.0.0.1:{port}", "--mode", "direct", "--timeout", "2"]) == EXIT_FAIL
    out = capsys.readouterr().out
    assert "connection failed" in out and "status=FAIL passed=0" in out
