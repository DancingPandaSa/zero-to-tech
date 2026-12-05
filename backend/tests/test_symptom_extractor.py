import pytest

from scripts.evaluate_extractor import evaluate, load_cases
from services.symptom_extractor import extract


def statuses(text: str) -> dict[str, str]:
    return {symptom: finding.status for symptom, finding in extract(text).findings.items()}


# ----- the three examples from the requirements -----------------------------

def test_english_list():
    assert statuses("I have a fever, cough and headache.") == {
        "fever": "present", "cough": "present", "headache": "present"}


def test_chinese_list_with_duration():
    result = extract("我最近兩天有發燒、咳嗽和肌肉痠痛。")
    assert {s: f.status for s, f in result.findings.items()} == {
        "fever": "present", "cough": "present", "muscle_pain": "present"}
    assert result.duration_days == 2


def test_contrast_with_negation():
    assert statuses("I have a sore throat but no fever.") == {"sore_throat": "present", "fever": "absent"}


# ----- negation, uncertainty, scope -----------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("no fever and I have a cough", {"fever": "absent", "cough": "present"}),
    ("沒有發燒、咳嗽，但喉嚨痛", {"fever": "absent", "cough": "absent", "sore_throat": "present"}),
    ("我不咳嗽", {"cough": "absent"}),
    ("I'm not sure if I have a fever", {"fever": "uncertain"}),
    ("我好像沒有發燒", {"fever": "uncertain"}),
    ("My lips are not blue", {"bluish_lips": "absent"}),
    ("喉嚨不痛", {"sore_throat": "absent"}),
    ("I have no energy", {"fatigue": "present"}),          # "no" inside the term is not a negation
])
def test_negation_and_uncertainty(text, expected):
    assert statuses(text) == expected


def test_longer_term_wins_over_shorter():
    assert statuses("喘不過氣") == {"trouble_breathing": "present"}
    assert statuses("chest pain") == {"chest_pain": "present"}


def test_unmentioned_symptoms_are_not_reported():
    assert statuses("Hello, can you help me?") == {}


# ----- temperature ----------------------------------------------------------

def test_fahrenheit_is_converted_and_sets_fever():
    result = extract("temp 101F")
    assert result.measured_temp_c == 38.3
    assert result.findings["fever"].status == "present"


def test_temperature_below_threshold_does_not_mean_no_fever():
    result = extract("Temperature 37.2, mild cough.")
    assert result.measured_temp_c == 37.2
    assert "fever" not in result.findings          # unknown, not absent


def test_threshold_is_inclusive():
    assert extract("體溫38.0度").findings["fever"].status == "present"
    assert "fever" not in extract("體溫37.9度").findings


def test_implausible_number_is_ignored():
    assert extract("I am 70 degrees tired").measured_temp_c is None


# ----- duration -------------------------------------------------------------

@pytest.mark.parametrize("text, days", [
    ("for two days", 2), ("for 3 days", 3), ("a week", 7), ("three weeks", 21),
    ("兩天", 2), ("十天", 10), ("十四天", 14), ("一個禮拜", 7), ("兩個星期", 14),
    ("since yesterday", 1), ("昨天開始", 1), ("前天開始", 2), ("今天早上開始", 0),
    ("今天體溫37.5", None),           # 今天 dates the measurement, not the onset
    ("no time mentioned", None),
])
def test_duration(text, days):
    assert extract(text).duration_days == days


# ----- evaluation set -------------------------------------------------------

def test_evaluation_set_thresholds():
    """Development-set targets from the implementation plan. Red flags must never be missed."""
    report = evaluate(load_cases())
    assert report.red_flag_recall == 1.0, report.failures
    assert report.present_precision >= 0.9
    assert report.present_recall >= 0.9
    assert report.absent_accuracy >= 0.9
    assert report.uncertain_accuracy >= 0.9
    assert report.duration_accuracy >= 0.9
