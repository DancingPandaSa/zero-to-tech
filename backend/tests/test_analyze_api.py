import logging

import pytest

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
    assert data["symptoms"]["fever"] == {"status": "present", "source": "text", "evidence": "fever", "label": None,
                                        "experiencer": "self", "temporality": "current"}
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
    assert data["symptoms"]["fever"] == {"status": "absent", "source": "answer", "evidence": None, "label": None,
                                        "experiencer": None, "temporality": None}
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
    data = analyze(client, message="I can't catch my breath and my lips are turning blue")
    assert data["triage"]["level"] == "emergency"
    assert {s["id"] for s in data["triage"]["matched_signs"]} == {"trouble_breathing", "bluish_lips"}
    assert data["follow_up_questions"] == []
    assert data["symptoms"]["bluish_lips"]["status"] == "present"   # red flags appear once mentioned


def test_red_flags_carry_a_label(client):
    # A negated or answered red flag is shown in the clue list but not in triage, so it needs its own name.
    data = analyze(client, message="I have a cough", answers={"trouble_breathing": "no"})
    assert data["symptoms"]["trouble_breathing"]["label"] == "Trouble breathing"
    assert data["symptoms"]["cough"]["label"] is None
    negated = analyze(client, message="No trouble breathing")
    assert negated["symptoms"]["trouble_breathing"]["status"] == "absent"
    assert negated["symptoms"]["trouble_breathing"]["label"] == "Trouble breathing"


def test_message_without_symptoms(client):
    data = analyze(client, message="hello")
    assert data["triage"]["level"] == "none"
    assert [q["id"] for q in data["follow_up_questions"]] == ["fever", "cough", "sore_throat"]


def test_legacy_locale_is_accepted_and_ignored(client):
    # Replaces the zh-TW text test: "locale" stays in the contract but every response is English.
    english = analyze(client, message="cough")
    legacy = analyze(client, message="cough", locale="zh-TW")
    for key in ("disclaimer", "limitations", "follow_up_questions", "triage"):
        assert legacy[key] == english[key]
    assert english["disclaimer"].startswith("Educational project")


def test_non_english_text_gets_an_english_notice(client):
    data = analyze(client, message="\u6211\u547c\u5438\u56f0\u96e3")   # Chinese for "I have trouble breathing"
    assert data["input_notice"].startswith("Germ Detective reads English only")
    # Not read, so no symptom is claimed either way; the safety text is still returned.
    assert all(finding["status"] == "unknown" for finding in data["symptoms"].values())
    assert data["triage"]["general_advice"]
    assert any("can miss important symptoms" in item for item in data["limitations"])


def test_english_text_has_no_notice(client):
    assert analyze(client, message="I have a fever")["input_notice"] is None


def test_safety_notice_is_always_returned(client):
    # medical-safety.md §2: these four statements come with every result, emergency or not.
    for message in ("hello", "I have a cough", "I can't breathe"):
        text = " ".join(analyze(client, message=message)["limitations"])
        assert "can miss important symptoms" in text
        assert "cannot reliably tell how urgent" in text
        assert "does not rule out a serious condition" in text
        assert "education and research only" in text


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


def test_context_fields_are_added_for_text_findings(client):
    data = analyze(client, message="My son has a cough. I had a fever last month.")
    assert data["symptoms"]["cough"]["experiencer"] == "family"
    assert data["symptoms"]["fever"]["temporality"] == "past"
    assert data["symptoms"]["headache"]["experiencer"] is None   # unknown symptoms carry no context


def test_family_red_flag_still_triggers_emergency(client):
    # Someone else may need care right away; triage ignores experiencer and temporality for now.
    data = analyze(client, message="My daughter's lips are turning blue.")
    assert data["symptoms"]["bluish_lips"]["experiencer"] == "family"
    assert data["triage"]["level"] == "emergency"


# Pending medical rules (docs/germ-detective/medical-safety.md §4). These tests pin TODAY's
# conservative behaviour so it cannot change by accident; they are not a medical judgement.
# Changing any of them needs clinician review first.
@pytest.mark.parametrize("message, symptom, experiencer, temporality", [
    ("A coworker has chest pain.", "chest_pain", "other", "current"),                  # PMR-1 other person
    ("I had seizures when I was a teenager.", "seizure", "self", "past"),              # PMR-2 past
    ("I was confused yesterday but it's gone now.", "confusion", "self", "resolved"),  # PMR-3 resolved
    ("My dad had chest pain last year.", "chest_pain", "family", "past"),              # PMR-1 + PMR-2
])
def test_pending_rule_red_flags_still_trigger(client, message, symptom, experiencer, temporality):
    data = analyze(client, message=message)
    finding = data["symptoms"][symptom]
    assert (finding["status"], finding["experiencer"], finding["temporality"]) == ("present", experiencer, temporality)
    assert data["triage"]["level"] == "emergency"


def test_uncertain_and_hypothetical_red_flags_trigger(client):
    # PMR-4: "might" / "what if" are uncertain, and uncertain warning signs trigger (never "absent").
    for message in ("I might have some chest pain.", "What should I do if my lips turn blue?"):
        assert analyze(client, message=message)["triage"]["level"] == "emergency"
