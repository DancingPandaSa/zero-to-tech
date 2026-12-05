import logging

from fastapi.testclient import TestClient

from dependencies import get_analysis_service
from main import app

URL = "/api/symptoms/analyze"


def analyze(client, **body):
    response = client.post(URL, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_response_contract(client):
    data = analyze(client, message="I have a fever and cough for two days.")
    assert set(data) >= {
        "request_id", "symptoms", "duration_days", "follow_up_questions", "predictions",
        "test_information", "prevention_information", "triage", "model_status", "model_version",
        "limitations", "sources", "disclaimer"}
    assert data["symptoms"]["fever"] == {"status": "present", "source": "text", "evidence": "fever", "label": None}
    assert data["symptoms"]["headache"]["status"] == "unknown"
    assert data["duration_days"] == 2


def test_predictions_are_never_invented(client):
    data = analyze(client, message="fever, cough, sore throat, headache, short of breath")
    for result in data["predictions"].values():
        assert result["value"] is None
        assert result["status"] == "not_available"
    assert data["model_status"] == "no_validated_model"
    assert data["model_version"] is None


def test_answers_override_text(client):
    data = analyze(client, message="I have a fever", answers={"fever": "no", "cough": "not_sure"})
    assert data["symptoms"]["fever"] == {"status": "absent", "source": "answer", "evidence": None, "label": None}
    assert data["symptoms"]["cough"]["status"] == "uncertain"
    assert "cough" not in [q["id"] for q in data["follow_up_questions"]]


def test_context_duration_and_temperature(client):
    data = analyze(client, message="cough", context={"duration_days": 4, "measured_temp_c": 38.4})
    assert data["duration_days"] == 4
    assert data["symptoms"]["fever"]["status"] == "present"
    assert data["measured_temp_c"] == 38.4


def test_follow_up_round_trip_ends(client):
    first = analyze(client, message="I have a cough")
    assert [q["id"] for q in first["follow_up_questions"]] == ["trouble_breathing", "fever", "duration_days"]
    second = analyze(client, message="I have a cough",
                     answers={"trouble_breathing": "no", "fever": "yes", "sore_throat": "no"},
                     context={"duration_days": 2})
    assert second["follow_up_questions"] == []


def test_emergency_sign(client):
    data = analyze(client, message="我呼吸困難，嘴唇發紫", locale="zh-TW")
    assert data["triage"]["level"] == "emergency"
    assert {s["id"] for s in data["triage"]["matched_signs"]} == {"trouble_breathing", "bluish_lips"}
    assert data["follow_up_questions"] == []
    assert data["symptoms"]["bluish_lips"]["status"] == "present"   # red flags appear once mentioned


def test_red_flags_carry_a_localized_label(client):
    # A negated or answered red flag is shown in the clue list but not in triage, so it needs its own name.
    data = analyze(client, message="I have a cough", answers={"trouble_breathing": "no"})
    assert data["symptoms"]["trouble_breathing"]["label"] == "Trouble breathing"
    assert data["symptoms"]["cough"]["label"] is None
    zh = analyze(client, message="沒有呼吸困難", locale="zh-TW")
    assert zh["symptoms"]["trouble_breathing"]["status"] == "absent"
    assert zh["symptoms"]["trouble_breathing"]["label"] == "呼吸困難"


def test_message_without_symptoms(client):
    data = analyze(client, message="hello")
    assert data["triage"]["level"] == "none"
    assert [q["id"] for q in data["follow_up_questions"]] == ["fever", "cough", "sore_throat"]


def test_locale_changes_text(client):
    data = analyze(client, message="咳嗽", locale="zh-TW")
    assert data["disclaimer"].startswith("教育用途")
    assert data["follow_up_questions"][0]["text"] == "你現在有呼吸困難的情況嗎？"


def test_validation_error_format(client):
    response = client.post(URL, json={"message": "x" * 1001, "answers": {"not_a_symptom": "yes"}})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "INVALID_REQUEST"
    assert error["stage"] == "api.symptoms.analyze"
    assert {f["field"] for f in error["fields"]} >= {"message"}
    assert error["request_id"] == response.headers["x-request-id"]


def test_unknown_fields_are_rejected(client):
    assert client.post(URL, json={"message": "cough", "extra": 1}).status_code == 422


def test_request_id_is_echoed_when_safe(client):
    response = client.post(URL, json={"message": "cough"}, headers={"X-Request-ID": "abc-123"})
    assert response.headers["x-request-id"] == "abc-123"
    assert response.json()["request_id"] == "abc-123"


def test_unsafe_request_id_is_replaced(client):
    response = client.post(URL, json={"message": "cough"}, headers={"X-Request-ID": "bad id\nINJECTED"})
    assert response.headers["x-request-id"] != "bad id\nINJECTED"
    assert len(response.headers["x-request-id"]) == 32


def test_symptom_text_is_not_logged(client, caplog):
    secret = "Unique sentence about my fever 7f3a"
    with caplog.at_level(logging.DEBUG):
        analyze(client, message=secret)
    assert caplog.records, "analysis should log its stage"
    assert all("7f3a" not in record.getMessage() for record in caplog.records)


def test_unexpected_error_returns_request_id():
    class Broken:
        def analyze(self, *_):
            raise RuntimeError("boom")

    app.dependency_overrides[get_analysis_service] = lambda: Broken()
    try:
        with TestClient(app, raise_server_exceptions=False) as raw:
            response = raw.post(URL, json={"message": "cough"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert response.json()["error"]["request_id"]
