from services.follow_up import MAX_QUESTIONS_PER_ROUND, next_questions
from services.symptom_lexicon import ALL_SYMPTOMS


def unknown_except(**known) -> dict[str, str]:
    return {symptom: known.get(symptom, "unknown") for symptom in ALL_SYMPTOMS}


def ids(questions) -> list[str]:
    return [question.id for question in questions]


def test_red_flag_question_comes_first():
    questions = next_questions(unknown_except(cough="present"), None, "none", "en")
    assert ids(questions) == ["trouble_breathing", "fever", "duration_days"]
    assert questions[0].reason == "red_flag"
    assert len(questions) <= MAX_QUESTIONS_PER_ROUND


def test_no_questions_during_an_emergency():
    assert next_questions(unknown_except(chest_pain="present"), None, "emergency", "en") == []


def test_without_any_symptom_ask_core_symptoms_only():
    assert ids(next_questions(unknown_except(), None, "none", "en")) == ["fever", "cough", "sore_throat"]


def test_not_sure_is_never_asked_again():
    statuses = unknown_except(cough="present", trouble_breathing="uncertain", fever="uncertain")
    assert ids(next_questions(statuses, None, "none", "en")) == ["duration_days", "sore_throat"]


def test_conversation_ends_when_priority_items_are_known():
    statuses = unknown_except(cough="present", trouble_breathing="absent", fever="absent", sore_throat="absent")
    assert next_questions(statuses, 3, "none", "en") == []


def test_question_format():
    questions = next_questions(unknown_except(cough="present"), None, "none", "zh-TW")
    yes_no, duration = questions[0], questions[2]
    assert yes_no.kind == "yes_no_unsure" and yes_no.options == ["yes", "no", "not_sure"]
    assert duration.kind == "number" and duration.options == []
    assert yes_no.text == "你現在有呼吸困難的情況嗎？"
