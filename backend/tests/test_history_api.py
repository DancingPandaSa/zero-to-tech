"""Phase 3: /api/history integration tests through the real app, lifespan and middleware.

Every test starts the app with its own temporary database and synthetic data only (tests/history_support.py).
"Visitor B" is a second TestClient with its own cookie jar, i.e. a different browser.
"""

import json
import logging
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import timedelta
from http.cookies import SimpleCookie

import pytest
from fastapi.testclient import TestClient

from main import app
from schemas.symptoms import AnalyzeResponse
from services.history_service import STORED_FINDING_FIELDS
from tests.history_support import SYNTHETIC_MARKER, SYNTHETIC_MESSAGES

ORIGIN = "http://localhost:3000"
SECRET = "synthetic-test-secret-0123456789abcdef"
MESSAGE = SYNTHETIC_MESSAGES[0]
HISTORY_VARIABLES = ("HISTORY_", "GERM_LAB_", "COOKIE_", "PUBLIC_ORIGIN", "CORS_ORIGINS", "SESSION_TTL_DAYS",
                     "BACKUP_RETENTION_DAYS", "PURGE_INTERVAL_MINUTES")


# ----- helpers -----

@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "history.db"


@pytest.fixture
def configure(monkeypatch, db_path):
    """Set a clean history environment; keyword arguments override (None removes a variable)."""
    for name in list(os.environ):
        if name.startswith(HISTORY_VARIABLES):
            monkeypatch.delenv(name)

    def apply(**overrides):
        values = {"HISTORY_ENABLED": "true", "GERM_LAB_DB_PATH": str(db_path), "GERM_LAB_SECRET_KEY": SECRET,
                  "GERM_LAB_RELEASE": "test-release", **overrides}
        for name, value in values.items():
            if value is None:
                monkeypatch.delenv(name, raising=False)
            else:
                monkeypatch.setenv(name, value)
    return apply


@contextmanager
def running(configure, **overrides):
    configure(**overrides)
    with TestClient(app) as client:          # "with" runs the lifespan, which reads the environment
        yield client


@pytest.fixture
def client(configure):
    with running(configure) as test_client:
        yield test_client


def other_visitor(**kwargs) -> TestClient:
    """A second browser: same running app, its own cookie jar (no lifespan restart)."""
    return TestClient(app, **kwargs)


def displayed_from(result: dict) -> dict:
    return {"symptom_statuses": {k: v["status"] for k, v in result["symptoms"].items()},
            "triage_level": result["triage"]["level"], "duration_days": result["duration_days"],
            "measured_temp_c": result["measured_temp_c"], "model_status": result["model_status"]}


def completed_analysis(client, message=MESSAGE):
    """Analyse, answer every follow-up question with "no", and return (request, displayed) for a finished result."""
    answers = {}
    for _ in range(10):
        result = client.post("/api/symptoms/analyze",
                             json={"message": message, "answers": answers, "context": {"duration_days": 3}}).json()
        if not result["follow_up_questions"]:
            break
        answers.update({q["id"]: "no" for q in result["follow_up_questions"] if q["kind"] == "yes_no_unsure"})
    assert not result["follow_up_questions"]
    return {"message": message, "answers": answers, "context": {"duration_days": 3}}, displayed_from(result)


def save(client, analysis, displayed, *, key=None, csrf=None, origin=ORIGIN, consent=True, save_message=False,
         cookie=None, headers=None):
    sent = dict(headers or {})
    if origin is not None:
        sent["Origin"] = origin
    if csrf is not None:
        sent["X-CSRF-Token"] = csrf
    if cookie is not None:
        sent["Cookie"] = f"gl_session={cookie}"
    body = {"analysis": analysis, "consent": consent, "save_message": save_message,
            "idempotency_key": key or str(uuid.uuid4()), "displayed": displayed}
    return client.post("/api/history", json=body, headers=sent)


def cookies_set(response) -> list:
    """Parsed Set-Cookie headers for gl_session."""
    found = []
    for header in response.headers.get_list("set-cookie"):
        parsed = SimpleCookie()
        parsed.load(header)
        if "gl_session" in parsed:
            found.append((parsed["gl_session"], header))
    return found


def token_from(response) -> str:
    return cookies_set(response)[0][0].value


def rows(db_path, sql, *args):
    connection = sqlite3.connect(db_path)
    try:
        return connection.execute(sql, args).fetchall()
    finally:
        connection.close()


@pytest.fixture
def saved(client):
    """A first save by visitor A: (client, analysis, displayed, save response)."""
    analysis, displayed = completed_analysis(client)
    response = save(client, analysis, displayed)
    assert response.status_code == 201, response.text
    return client, analysis, displayed, response


# ----- enabling, disabling and start-up failures -----

def test_history_is_disabled_by_default_and_opens_no_database(configure, db_path):
    with running(configure, HISTORY_ENABLED=None) as client:
        assert client.get("/api/history/session").json() == {
            "status": "disabled", "active": False, "csrf_token": None, "retention_days": None,
            "deletion_days": None, "session_expires_at": None, "record_count": 0, "max_records": None}
        assert client.get("/api/history").status_code == 503
        assert client.get("/api/history").json()["error"]["code"] == "HISTORY_DISABLED"
        analysis, displayed = completed_analysis(client)
        refused = save(client, analysis, displayed)
        assert refused.status_code == 503 and refused.json()["error"]["code"] == "HISTORY_DISABLED"
        assert "set-cookie" not in refused.headers
    assert not db_path.exists() and not db_path.parent.joinpath("history.db-wal").exists()


@pytest.mark.parametrize("overrides", [
    {"GERM_LAB_DB_PATH": "/dev/null/impossible/history.db"},              # cannot create the folder
    {"SESSION_TTL_DAYS": "0"},                                             # invalid configuration
    {"COOKIE_SECURE": "true", "PUBLIC_ORIGIN": "https://germlab.example", "GERM_LAB_SECRET_KEY": None},
])
def test_initialisation_failure_leaves_every_other_feature_working(configure, overrides):
    with running(configure, **overrides) as client:
        assert client.get("/api/history/session").json()["status"] == "unavailable"
        assert client.get("/api/history").json()["error"]["code"] == "HISTORY_UNAVAILABLE"
        assert client.post("/api/symptoms/analyze", json={"message": MESSAGE}).status_code == 200
        assert client.get("/api/knowledge/tests").status_code == 200
        assert client.get("/api/infections").status_code == 200
        assert client.get("/").status_code == 200


# ----- the Analyze contract is untouched -----

def test_analyze_contract_is_unchanged_and_never_creates_a_session(client, db_path):
    response = client.post("/api/symptoms/analyze", json={"message": MESSAGE, "context": {"duration_days": 3}})
    assert response.status_code == 200
    assert set(response.json()) == set(AnalyzeResponse.model_fields)
    assert "set-cookie" not in response.headers
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(0,)]


def test_analyze_ignores_a_history_cookie(saved, db_path):
    client, *_ , first = saved
    response = client.post("/api/symptoms/analyze", json={"message": MESSAGE},
                           headers={"Cookie": f"gl_session={token_from(first)}"})
    assert response.status_code == 200 and "set-cookie" not in response.headers


# ----- first save, cookie, reuse -----

def test_first_save_creates_a_session_a_cookie_and_a_minimal_record(saved, db_path):
    client, analysis, displayed, response = saved
    body = response.json()
    cookie, header = cookies_set(response)[0]
    assert cookie["httponly"] and cookie["path"] == "/api/history" and cookie["samesite"].lower() == "lax"
    assert cookie["max-age"] == str(30 * 86_400) and not cookie["secure"]
    assert body["replayed"] is False and len(body["csrf_token"]) == 64
    record = body["record"]
    assert record["message"] is None and record["has_message"] is False
    assert record["versions"]["extractor_rules"] == "v4" and record["versions"]["app_release"] == "test-release"
    assert record["versions"]["result_schema"] == 1
    assert set(record["result"]) == {"symptoms", "duration_days", "measured_temp_c", "triage", "input_notice_shown"}
    for finding in record["result"]["symptoms"].values():
        assert set(finding) == set(STORED_FINDING_FIELDS)            # allowlist: exactly these fields
    stored = rows(db_path, "SELECT result_json, message_text FROM analysis_records")
    assert len(stored) == 1 and stored[0][1] is None
    for forbidden in ("evidence", "age_60_plus", "contact_with_confirmed", SYNTHETIC_MARKER, "fever and cough"):
        assert forbidden not in stored[0][0]
    assert rows(db_path, "SELECT token_hash FROM sessions")[0][0] != token_from(response)   # only the hash


def test_a_second_save_reuses_the_session(saved, db_path):
    client, analysis, displayed, first = saved
    second = save(client, analysis, displayed, csrf=first.json()["csrf_token"])
    assert second.status_code == 201
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(1,)]
    assert client.get("/api/history").json()["total"] == 2


def test_csrf_token_is_recovered_after_a_reload(saved):
    client, *_, first = saved
    info = client.get("/api/history/session").json()             # a reloaded page asks again
    assert info["active"] is True and info["csrf_token"] == first.json()["csrf_token"]
    assert info["record_count"] == 1


def test_original_text_is_stored_only_with_its_own_consent(client, db_path):
    analysis, displayed = completed_analysis(client)
    with_text = save(client, analysis, displayed, save_message=True)
    assert with_text.status_code == 201
    record = with_text.json()["record"]
    assert record["message"] == MESSAGE and record["has_message"] is True
    detail = client.get(f"/api/history/{record['id']}").json()
    assert detail["message"] == MESSAGE


# ----- CSRF and Origin -----

def test_saves_with_a_session_need_the_right_csrf_token(saved, db_path):
    client, analysis, displayed, first = saved
    for csrf in (None, "0" * 64, first.json()["csrf_token"][:-1] + ("1" if first.json()["csrf_token"][-1] != "1" else "2")):
        response = save(client, analysis, displayed, csrf=csrf)
        assert response.status_code == 403 and response.json()["error"]["code"] == "CSRF_FAILED"
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(1,)]


def test_another_visitors_csrf_token_does_not_work(saved):
    client, analysis, displayed, first = saved
    visitor_b = other_visitor()
    b_first = save(visitor_b, analysis, displayed)
    response = save(client, analysis, displayed, csrf=b_first.json()["csrf_token"])
    assert response.status_code == 403


@pytest.mark.parametrize("origin", [None, "http://evil.example", "null", "http://localhost:3000/", "https://localhost:3000"])
def test_state_changing_requests_need_an_allowed_origin(saved, db_path, origin):
    client, analysis, displayed, first = saved
    csrf = first.json()["csrf_token"]
    record_id = first.json()["record"]["id"]
    headers = {"X-CSRF-Token": csrf} | ({"Origin": origin} if origin is not None else {})
    responses = [
        save(client, analysis, displayed, csrf=csrf, origin=origin),
        client.delete(f"/api/history/{record_id}", headers=headers),
        client.delete("/api/history", headers=headers),
    ]
    for response in responses:
        assert response.status_code == 403 and response.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(1,)]


def test_first_save_without_origin_creates_nothing(client, db_path):
    analysis, displayed = completed_analysis(client)
    response = save(client, analysis, displayed, origin=None)
    assert response.status_code == 403 and "set-cookie" not in response.headers
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(0,)]


# ----- credentialed CORS -----

def test_preflight_allows_the_configured_origin_with_credentials(client):
    response = client.options("/api/history", headers={
        "Origin": ORIGIN, "Access-Control-Request-Method": "DELETE",
        "Access-Control-Request-Headers": "content-type,x-csrf-token,x-request-id"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ORIGIN       # exact, never "*"
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "DELETE" in response.headers["access-control-allow-methods"]
    assert "x-csrf-token" in response.headers["access-control-allow-headers"].lower()


def test_preflight_refuses_other_origins(client):
    response = client.options("/api/history", headers={"Origin": "http://evil.example",
                                                       "Access-Control-Request-Method": "POST"})
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cross_origin_responses_allow_credentials_for_the_configured_origin(client):
    response = client.get("/api/history/session", headers={"Origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


# ----- isolation and unusable cookies -----

def test_visitors_cannot_see_or_delete_each_others_records(saved):
    client, analysis, displayed, first = saved
    record_id = first.json()["record"]["id"]
    visitor_b = other_visitor()
    assert visitor_b.get(f"/api/history/{record_id}").status_code == 404
    assert visitor_b.get("/api/history").json()["items"] == []
    b_first = save(visitor_b, analysis, displayed)                     # B now has its own session
    b_csrf = b_first.json()["csrf_token"]
    assert visitor_b.get(f"/api/history/{record_id}").json()["error"]["code"] == "HISTORY_NOT_FOUND"
    assert visitor_b.delete(f"/api/history/{record_id}",
                            headers={"Origin": ORIGIN, "X-CSRF-Token": b_csrf}).status_code == 404
    assert [item["id"] for item in visitor_b.get("/api/history").json()["items"]] == [b_first.json()["record"]["id"]]
    assert client.get(f"/api/history/{record_id}").status_code == 200   # A still has it


@pytest.mark.parametrize("cookie", ["", "garbage", "A" * 43, "A" * 500, "'; DROP TABLE sessions; --"])
def test_unknown_or_malformed_cookies_reach_nothing_and_are_cleared(saved, cookie):
    client, *_, first = saved
    record_id = first.json()["record"]["id"]
    stranger = other_visitor()
    headers = {"Cookie": f"gl_session={cookie}"}
    assert stranger.get(f"/api/history/{record_id}", headers=headers).status_code == 404
    listing = stranger.get("/api/history", headers=headers)
    assert listing.json()["items"] == []
    if cookie:
        assert cookies_set(listing)[0][0]["max-age"] == "0"           # the useless cookie is removed


def test_malformed_record_ids_are_not_found(saved):
    client, *_ = saved
    for record_id in ("short", "x" * 23, "%27%20OR%201%3D1"):
        assert client.get(f"/api/history/{record_id}").status_code == 404


def test_errors_name_the_route_not_the_callers_path(saved, caplog):
    client, *_ = saved
    caplog.set_level(logging.INFO)
    probe = "injected0text0in0path00"
    response = client.get(f"/api/history/{probe}")
    assert response.json()["error"]["stage"] == "api.history.{record_id}"
    app_logs = [r.getMessage() for r in caplog.records if r.name.startswith(("germ_lab", "germ_detective", "api"))]
    assert app_logs and probe not in response.text and not any(probe in line for line in app_logs)


# ----- duplicates, conflicts and concurrency -----

def test_the_same_request_twice_returns_the_original_record(saved, db_path):
    client, analysis, displayed, first = saved
    key = str(uuid.uuid4())
    csrf = first.json()["csrf_token"]
    a = save(client, analysis, displayed, key=key, csrf=csrf)
    b = save(client, analysis, displayed, key=key, csrf=csrf)
    assert (a.status_code, b.status_code) == (201, 200)
    assert b.json()["replayed"] is True and b.json()["record"] == a.json()["record"]
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(2,)]


def test_the_same_key_with_different_content_is_refused(saved, db_path):
    client, analysis, displayed, first = saved
    key = str(uuid.uuid4())
    csrf = first.json()["csrf_token"]
    assert save(client, analysis, displayed, key=key, csrf=csrf).status_code == 201
    conflict = save(client, analysis, displayed, key=key, csrf=csrf, save_message=True)
    assert conflict.status_code == 409 and conflict.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert rows(db_path, "SELECT count(*) FROM analysis_records WHERE message_text IS NOT NULL") == [(0,)]


def _parallel(count, work):
    results, errors = [None] * count, []
    def run(index):
        try:
            results[index] = work(index)
        except Exception as error:   # surfaced below, so a thread failure fails the test
            errors.append(error)
    threads = [threading.Thread(target=run, args=(i,)) for i in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors, errors
    return results


def test_concurrent_identical_saves_store_one_record(saved, db_path):
    client, analysis, displayed, first = saved
    token, csrf, key = token_from(first), first.json()["csrf_token"], str(uuid.uuid4())
    responses = _parallel(8, lambda _: save(other_visitor(), analysis, displayed, key=key, csrf=csrf, cookie=token))
    assert sorted(r.status_code for r in responses) == [200] * 7 + [201]
    assert len({r.json()["record"]["id"] for r in responses}) == 1
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(2,)]


def test_two_tabs_saving_at_once_share_one_session(saved, db_path):
    client, analysis, displayed, first = saved
    token, csrf = token_from(first), first.json()["csrf_token"]
    responses = _parallel(4, lambda _: save(other_visitor(), analysis, displayed, csrf=csrf, cookie=token))
    assert all(r.status_code == 201 for r in responses)
    assert rows(db_path, "SELECT count(DISTINCT session_id), count(*) FROM analysis_records") == [(1, 5)]


def test_concurrent_first_saves_create_separate_isolated_sessions(client, db_path):
    analysis, displayed = completed_analysis(client)
    visitors = [other_visitor() for _ in range(5)]
    responses = _parallel(5, lambda i: save(visitors[i], analysis, displayed))
    assert all(r.status_code == 201 for r in responses)
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(5,)]
    for visitor, response in zip(visitors, responses):
        assert [i["id"] for i in visitor.get("/api/history").json()["items"]] == [response.json()["record"]["id"]]


# ----- consent, completed results, RESULT_CHANGED -----

@pytest.mark.parametrize(("consent", "code"), [(False, "CONSENT_REQUIRED"), ("true", "INVALID_REQUEST"),
                                               (1, "INVALID_REQUEST"), (None, "INVALID_REQUEST")])
def test_consent_must_be_the_json_value_true(client, db_path, consent, code):
    analysis, displayed = completed_analysis(client)
    response = save(client, analysis, displayed, consent=consent)
    assert response.status_code == 422 and response.json()["error"]["code"] == code
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(0,)]


def test_unknown_fields_are_refused(client):
    analysis, displayed = completed_analysis(client)
    response = client.post("/api/history", headers={"Origin": ORIGIN}, json={
        "analysis": analysis, "consent": True, "idempotency_key": str(uuid.uuid4()), "displayed": displayed,
        "sex": "female"})
    assert response.status_code == 422


def test_unfinished_analyses_are_not_saved(client, db_path):
    analysis = {"message": MESSAGE, "answers": {}, "context": {"duration_days": 3}}
    result = client.post("/api/symptoms/analyze", json=analysis).json()
    assert result["follow_up_questions"]                                  # questions still open
    response = save(client, analysis, displayed_from(result))
    assert response.status_code == 409 and response.json()["error"]["code"] == "FOLLOW_UP_PENDING"
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(0,)]


def test_a_changed_result_is_not_saved(client, db_path):
    analysis, displayed = completed_analysis(client)
    displayed["triage_level"] = "emergency"                               # not what the server computes
    response = save(client, analysis, displayed)
    assert response.status_code == 409 and response.json()["error"]["code"] == "RESULT_CHANGED"
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(0,)]


# ----- deletion, clear, revocation -----

def test_deleting_one_record(saved, db_path):
    client, analysis, displayed, first = saved
    record_id, csrf = first.json()["record"]["id"], first.json()["csrf_token"]
    response = client.delete(f"/api/history/{record_id}", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf})
    assert response.status_code == 204
    assert client.get(f"/api/history/{record_id}").status_code == 404
    assert client.delete(f"/api/history/{record_id}", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf}).status_code == 404
    assert rows(db_path, "SELECT kind, ref FROM deletion_tombstones") == [("record", record_id)]


def test_clear_history_revokes_the_session_and_clears_the_cookie(saved, db_path):
    client, analysis, displayed, first = saved
    token, csrf = token_from(first), first.json()["csrf_token"]
    response = client.delete("/api/history", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf})
    assert response.status_code == 204
    cleared, header = cookies_set(response)[0]
    assert cleared["max-age"] == "0" and cleared["path"] == "/api/history" and cleared["httponly"]
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(0,)]
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(0,)]
    assert rows(db_path, "SELECT kind FROM deletion_tombstones") == [("session",)]
    # The old cookie, replayed by a copy of the browser, reaches nothing:
    replay = other_visitor()
    assert replay.get("/api/history", headers={"Cookie": f"gl_session={token}"}).json()["items"] == []
    assert replay.get("/api/history/session", headers={"Cookie": f"gl_session={token}"}).json()["active"] is False


def test_clear_without_a_session_is_harmless(client):
    response = client.delete("/api/history", headers={"Origin": ORIGIN})
    assert response.status_code == 204 and cookies_set(response)[0][0]["max-age"] == "0"


# ----- expiry and renewal -----

def test_expired_records_and_sessions_are_unreachable_then_purged(saved, db_path):
    client, *_, first = saved
    runtime = app.state.history
    later = runtime.clock() + timedelta(days=31)
    runtime.clock = lambda: later
    assert client.get("/api/history").json()["items"] == []
    assert client.get(f"/api/history/{first.json()['record']['id']}").status_code == 404
    assert client.get("/api/history/session").json()["active"] is False
    runtime.purge_once()
    assert rows(db_path, "SELECT count(*) FROM sessions") == [(0,)]
    assert rows(db_path, "SELECT count(*) FROM analysis_records") == [(0,)]


def test_using_history_renews_the_cookie_with_the_same_attributes(saved):
    client, *_, first = saved
    created, _ = cookies_set(first)[0]
    runtime = app.state.history
    later = runtime.clock() + timedelta(hours=2)
    runtime.clock = lambda: later
    renewed, _ = cookies_set(client.get("/api/history"))[0]
    assert renewed.value == created.value
    for attribute in ("path", "httponly", "samesite", "max-age", "secure"):
        assert renewed[attribute] == created[attribute], attribute


def test_a_new_save_re_sends_the_cookie_so_the_browser_keeps_it_as_long_as_the_record(saved):
    """Phase 5: the server extends the session to the new record's expiry; the browser's Max-Age must follow,
    even within the hour in which ordinary use does not renew the cookie (design 7.5)."""
    client, analysis, displayed, first = saved
    token = token_from(first)
    second = save(client, analysis, displayed, csrf=first.json()["csrf_token"])     # a new key: a new record
    assert second.status_code == 201
    resent, _ = cookies_set(second)[0]
    assert resent.value == token and resent["max-age"] == str(30 * 86_400)


def test_a_replayed_save_does_not_need_to_re_send_the_cookie(saved):
    client, analysis, displayed, first = saved
    key = str(uuid.uuid4())
    created = save(client, analysis, displayed, key=key, csrf=first.json()["csrf_token"])
    replayed = save(client, analysis, displayed, key=key, csrf=first.json()["csrf_token"])
    assert created.status_code == 201 and cookies_set(created)
    assert replayed.status_code == 200 and replayed.json()["replayed"] is True
    assert cookies_set(replayed) == []                    # nothing new to keep; renewal follows the usual hour


def test_session_info_states_the_deletion_window(saved):
    client, *_ = saved
    info = client.get("/api/history/session").json()
    assert info["retention_days"] == 30 and info["deletion_days"] == 8     # 7 days of backups + 1 day of purge


def test_secure_cookies_in_production_mode(configure):
    with running(configure, COOKIE_SECURE="true", PUBLIC_ORIGIN="https://germlab.example") as _:
        client = TestClient(app, base_url="https://testserver")
        analysis, displayed = completed_analysis(client)
        response = save(client, analysis, displayed, origin="https://germlab.example")
        assert response.status_code == 201
        assert cookies_set(response)[0][0]["secure"]


# ----- limits -----

def test_record_limit(configure):
    with running(configure, HISTORY_MAX_RECORDS_PER_SESSION="1") as client:
        analysis, displayed = completed_analysis(client)
        first = save(client, analysis, displayed)
        second = save(client, analysis, displayed, csrf=first.json()["csrf_token"])
        assert second.status_code == 409 and second.json()["error"]["code"] == "HISTORY_LIMIT_REACHED"


def test_oversized_bodies_are_refused_before_parsing(client, caplog):
    caplog.set_level(logging.INFO)
    big = json.dumps({"padding": "x" * 20_000})
    declared = client.post("/api/history", content=big, headers={"Origin": ORIGIN, "Content-Type": "application/json"})
    streamed = client.post("/api/history", content=(chunk for chunk in [big[:10_000].encode(), big[10_000:].encode()]),
                           headers={"Origin": ORIGIN, "Content-Type": "application/json"})
    for response in (declared, streamed):
        assert response.status_code == 413 and response.json()["error"]["code"] == "REQUEST_TOO_LARGE"
        assert response.headers["cache-control"] == "no-store" and response.headers["x-request-id"]
    assert "stage=analyze" not in caplog.text                              # nothing was parsed or analysed
    client.post("/api/symptoms/analyze", json={"message": MESSAGE})
    assert "stage=analyze" in caplog.text                                  # control: the marker is really logged


def test_a_declared_oversized_body_is_refused_without_reading_it():
    """The guard must answer from Content-Length alone; reading the body first would defeat the limit."""
    import asyncio
    from middleware import HistoryRequestGuard

    async def downstream(scope, receive, send):
        raise AssertionError("the request reached the application")

    async def receive():
        raise AssertionError("the body was read")

    sent = []
    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/api/history", "headers": [(b"content-length", b"999999")],
             "state": {}, "app": None}
    asyncio.run(HistoryRequestGuard(downstream)(scope, receive, send))
    assert sent[0]["status"] == 413 and (b"cache-control", b"no-store") in sent[0]["headers"]


def test_rate_limits_with_retry_after(configure):
    with running(configure, HISTORY_SAVES_PER_HOUR="2", HISTORY_NEW_SESSIONS_PER_HOUR="1") as client:
        analysis, displayed = completed_analysis(client)
        first = save(client, analysis, displayed)
        assert first.status_code == 201
        newcomer = save(other_visitor(), analysis, displayed)                # a second new session from this address
        assert newcomer.status_code == 429 and int(newcomer.headers["retry-after"]) > 0
        third = save(client, analysis, displayed, csrf=first.json()["csrf_token"])
        assert third.status_code == 429 and third.json()["error"]["code"] == "RATE_LIMITED"


def test_forwarded_headers_from_clients_are_not_trusted(configure):
    with running(configure, HISTORY_SAVES_PER_HOUR="1") as client:
        analysis, displayed = completed_analysis(client)
        assert save(client, analysis, displayed).status_code == 201
        spoofed = save(other_visitor(), analysis, displayed,
                       headers={"X-Forwarded-For": "198.51.100.7", "X-Real-IP": "198.51.100.8"})
        assert spoofed.status_code == 429                                  # same real address, still limited


@pytest.mark.parametrize("limit", ["0", "101", "abc"])
def test_list_limit_is_validated(client, limit):
    assert client.get(f"/api/history?limit={limit}").status_code == 422


# ----- no-store and no sensitive data in logs or errors -----

def test_every_history_response_is_no_store(saved):
    client, analysis, displayed, first = saved
    record_id, csrf = first.json()["record"]["id"], first.json()["csrf_token"]
    responses = [
        first,
        client.get("/api/history/session"),
        client.get("/api/history"),
        client.get(f"/api/history/{record_id}"),
        client.get("/api/history/missing0000000000000000"),
        save(client, analysis, displayed, csrf=None),                        # 403
        save(client, analysis, displayed, consent=False, csrf=csrf),         # 422
        client.delete(f"/api/history/{record_id}", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf}),   # 204
    ]
    for response in responses:
        assert response.headers.get("cache-control") == "no-store", response.status_code


def test_disabled_history_responses_are_no_store(configure):
    with running(configure, HISTORY_ENABLED=None) as client:
        assert client.get("/api/history/session").headers["cache-control"] == "no-store"
        assert client.get("/api/history").headers["cache-control"] == "no-store"


def test_no_text_tokens_or_secrets_in_logs_or_errors(client, caplog):
    caplog.set_level(logging.DEBUG)
    analysis, displayed = completed_analysis(client)
    first = save(client, analysis, displayed, save_message=True)
    token, csrf = token_from(first), first.json()["csrf_token"]
    leaky_key = f"{SYNTHETIC_MARKER} free-text-in-a-key"
    bad = client.post("/api/history", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf}, json={
        "analysis": {**analysis, "answers": {leaky_key: "yes"}}, "consent": True,
        "idempotency_key": str(uuid.uuid4()), "displayed": displayed})
    assert bad.status_code == 422
    assert leaky_key not in bad.text and "free-text-in-a-key" not in bad.text
    errors = [save(client, analysis, displayed, csrf="0" * 64), save(client, analysis, displayed, consent=False, csrf=csrf)]
    logged = caplog.text
    for secret_value in (token, csrf, SECRET, MESSAGE, "free-text-in-a-key"):
        assert secret_value not in logged
        for response in errors:
            assert secret_value not in response.text
