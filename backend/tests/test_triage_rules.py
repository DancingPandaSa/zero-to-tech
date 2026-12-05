import pytest

from services.symptom_lexicon import CORE_SYMPTOMS, RED_FLAGS
from services.triage_rules import evaluate


def test_every_red_flag_in_the_lexicon_has_sourced_wording(knowledge):
    documented = {flag.id for flag in knowledge.red_flags}
    assert set(RED_FLAGS) <= documented


@pytest.mark.parametrize("flag_id", list(RED_FLAGS) + ["shortness_of_breath"])
@pytest.mark.parametrize("status", ["present", "uncertain"])
def test_each_red_flag_triggers_emergency(knowledge, flag_id, status):
    triage = evaluate({flag_id: status}, knowledge, "en")
    assert triage.level == "emergency"
    assert [sign.id for sign in triage.matched_signs] == [flag_id]
    assert triage.message and triage.sources
    assert all(sign.source_wording for sign in triage.matched_signs)


def test_negated_red_flag_does_not_trigger_but_general_advice_is_given(knowledge):
    triage = evaluate({"trouble_breathing": "absent", "chest_pain": "absent"}, knowledge, "en")
    assert triage.level == "none"
    assert triage.message is None
    assert triage.general_advice
    assert triage.sources


def test_ordinary_symptoms_do_not_trigger(knowledge):
    ordinary = {symptom: "present" for symptom in CORE_SYMPTOMS if symptom != "shortness_of_breath"}
    assert evaluate(ordinary, knowledge, "en").level == "none"


def test_messages_follow_locale(knowledge):
    triage = evaluate({"chest_pain": "present"}, knowledge, "zh-TW")
    assert "119" in triage.message
    assert triage.matched_signs[0].label == "胸痛或胸悶"
