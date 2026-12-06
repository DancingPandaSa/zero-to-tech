"""Symptom extractor tests (English only since v4).

The Chinese cases of v1–v3 were replaced one-for-one by English cases that check the same rule
(listed in docs/germ-detective/testing.md, "Removed Chinese runtime tests"). The bilingual
fixture files are kept unchanged as historical data; english_cases() selects their English part.
"""

from pathlib import Path

import pytest

from scripts.evaluate_extractor import english_cases, evaluate, load_cases
from services.symptom_extractor import extract

FIXTURES = Path(__file__).parent / "fixtures"


def statuses(text: str) -> dict[str, str]:
    return {symptom: finding.status for symptom, finding in extract(text).findings.items()}


def context(text: str) -> dict[str, tuple[str, str, str]]:
    return {symptom: (f.status, f.experiencer, f.temporality) for symptom, f in extract(text).findings.items()}


# ----- the examples from the requirements -----------------------------------

def test_english_list():
    assert statuses("I have a fever, cough and headache.") == {
        "fever": "present", "cough": "present", "headache": "present"}


def test_list_with_duration():
    result = extract("I've had a fever, cough and muscle aches for the last two days.")
    assert {s: f.status for s, f in result.findings.items()} == {
        "fever": "present", "cough": "present", "muscle_pain": "present"}
    assert result.duration_days == 2


def test_contrast_with_negation():
    assert statuses("I have a sore throat but no fever.") == {"sore_throat": "present", "fever": "absent"}


# ----- negation, uncertainty, scope -----------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("no fever and I have a cough", {"fever": "absent", "cough": "present"}),
    ("No fever or cough, but a sore throat", {"fever": "absent", "cough": "absent", "sore_throat": "present"}),
    ("I'm not coughing", {"cough": "absent"}),
    ("I'm not sure if I have a fever", {"fever": "uncertain"}),
    ("I probably don't have a fever", {"fever": "uncertain"}),
    ("My lips are not blue", {"bluish_lips": "absent"}),
    ("My throat doesn't hurt", {"sore_throat": "absent"}),
    ("I have no energy", {"fatigue": "present"}),          # "no" inside the term is not a negation
])
def test_negation_and_uncertainty(text, expected):
    assert statuses(text) == expected


def test_longer_term_wins_over_shorter():
    assert statuses("I can't catch my breath") == {"trouble_breathing": "present"}
    assert statuses("chest pain") == {"chest_pain": "present"}
    assert statuses("excruciating muscle pain") == {"severe_muscle_pain": "present"}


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
    assert extract("temp 38.0").findings["fever"].status == "present"
    assert "fever" not in extract("temp 37.9").findings


def test_implausible_number_is_ignored():
    assert extract("I am 70 degrees tired").measured_temp_c is None


def test_a_measured_temperature_is_not_the_word_fever():
    # v4: "a temperature" means fever (AU/UK), but "a temperature of 37.5" is only a reading.
    assert "fever" not in extract("I had a temperature of 37.5 this morning.").findings
    assert extract("I've got a temperature.").findings["fever"].status == "present"
    assert extract("A temperature of 39 last night.").findings["fever"].status == "present"   # from the number


# ----- duration -------------------------------------------------------------

@pytest.mark.parametrize("text, days", [
    ("for two days", 2), ("for 3 days", 3), ("a week", 7), ("three weeks", 21),
    ("ten days", 10), ("fourteen days", 14), ("a couple of weeks", 14),
    ("since yesterday", 1), ("since last night", 1), ("since the day before yesterday", 2),
    ("started this morning", 0),
    ("temp 37.5 today", None),           # "today" dates the measurement, not the onset
    ("no time mentioned", None),
])
def test_duration(text, days):
    assert extract(text).duration_days == days


# ----- evaluation sets (English part of the historical bilingual files) ------

def test_evaluation_set_thresholds():
    """Development-set targets from the implementation plan. Red flags must never be missed."""
    report = evaluate(english_cases(load_cases()))
    assert report.red_flag_recall == 1.0, report.failures
    assert report.present_precision >= 0.9
    assert report.present_recall >= 0.9
    assert report.absent_accuracy >= 0.9
    assert report.uncertain_accuracy >= 0.9
    assert report.duration_accuracy >= 0.9
    assert report.exact_sentences >= 59      # of 60 English sentences (v3: 58)


# ----- Phase 4: fixes found by the challenge set (docs/germ-detective/error-analysis.md) -----

@pytest.mark.parametrize("text, expected", [
    ("Headache yes, fever no.", {"headache": "present", "fever": "absent"}),
    ("Fever? No.", {"fever": "absent"}),                                   # v4 question and answer
    ("Neither fever nor chills, only a stuffy nose.", {"fever": "absent", "runny_nose": "present"}),
    ("no fever no cough just a headache", {"fever": "absent", "cough": "absent", "headache": "present"}),
    ("Not just a cough, I also have a fever.", {"cough": "present", "fever": "present"}),
    ("I wouldn't say I'm short of breath.", {"shortness_of_breath": "absent"}),
    ("I don't feel short of breath.", {"shortness_of_breath": "absent"}),
    ("I don't think I have a fever.", {"fever": "uncertain"}),
    ("Probably no fever.", {"fever": "uncertain"}),
])
def test_negation_scope_fixes(text, expected):
    assert statuses(text) == expected


@pytest.mark.parametrize("text, red_flag", [
    ("Gasping for air.", "trouble_breathing"),
    ("Struggling for air.", "trouble_breathing"),
    ("He hasn't peed all day.", "not_urinating"),
    ("It feels like an elephant is sitting on my chest.", "chest_pain"),
    ("There's a heavy weight on my chest.", "chest_pain"),
    ("His lips look a bit purple.", "bluish_lips"),
    ("The pain in my stomach won't go away.", "abdominal_pain"),
    # v4 re-freeze: found by the clean-runtime smoke test; any possessive, not only "my"
    ("My son can't catch his breath.", "trouble_breathing"),
    ("There's a heavy weight on her chest.", "chest_pain"),
    ("The pain in his belly won't go away.", "abdominal_pain"),
])
def test_red_flag_phrasings(text, red_flag):
    assert statuses(text).get(red_flag) == "present"


def test_symptom_inside_a_long_gap_is_still_found():
    assert statuses("Felt better for a day then the cough came back.") == {
        "cough": "present", "symptoms_return": "present"}


@pytest.mark.parametrize("text, symptom, status", [
    ("Her lips are not purple.", "bluish_lips", "absent"),        # negation inside a long gap
    ("My nose is not running.", "runny_nose", "absent"),
])
def test_negation_inside_gaps(text, symptom, status):
    assert statuses(text)[symptom] == status


@pytest.mark.parametrize("text", [
    "He came back from school with a cough.",    # "came back" alone is not a returning symptom
    "He came back home, and he has a cough.",
    "No, I'm fine.",                               # a lone "no" negates nothing
])
def test_no_false_red_flags(text):
    assert not set(statuses(text)) & {"symptoms_return", "chest_pain", "trouble_breathing"}


def test_challenge_set_after_fixes():
    """Regression floor for the challenge set. It was used for tuning after v1, so this is no longer a held-out score."""
    report = evaluate(english_cases(load_cases(FIXTURES / "symptom_challenge.jsonl")))
    assert report.red_flag_recall == 1.0
    assert report.absent_accuracy == 1.0
    assert report.exact_sentences >= 28      # of 30 English sentences (v3: 28)


# ----- v3 context: experiencer and temporality -------------------------------

@pytest.mark.parametrize("text, symptom, experiencer", [
    ("I have a fever.", "fever", "self"),
    ("Fever and cough.", "fever", "self"),                           # nobody mentioned → the user
    ("My son has a fever.", "fever", "family"),
    ("Kid has a runny nose.", "runny_nose", "family"),
    ("My coworker has a cough.", "cough", "other"),
    ("She is hard to wake.", "hard_to_wake", "other"),               # he/she with nobody before → other
    ("My mom is sick. She has a fever.", "fever", "family"),         # he/she points back
    ("My wife has a sore throat and I have a headache.", "headache", "self"),
    ("My son has a fever and keeps coughing.", "cough", "family"),
    ("My boy's got a fever.", "fever", "family"),
    ("My friend says his throat hurts.", "sore_throat", "other"),
    ("As a kid I had asthma; now I have a cough.", "cough", "self"),   # a time phrase is not a person
])
def test_experiencer(text, symptom, experiencer):
    assert context(text)[symptom][1] == experiencer


@pytest.mark.parametrize("text, symptom, status, temporality", [
    ("I have a cough.", "cough", "present", "current"),
    ("Coughing since last week.", "cough", "present", "current"),          # onset, still going on
    ("The headache started two weeks ago.", "headache", "present", "current"),
    ("Started coughing last week.", "cough", "present", "current"),
    ("I had a fever last month.", "fever", "present", "past"),
    ("Last year, I had seizures.", "seizure", "present", "past"),          # time-only clause → next clause
    ("When I was little I often had headaches.", "headache", "present", "past"),
    ("Had pneumonia last year, now it's just a cough.", "cough", "present", "current"),  # "now" blocks "last year"
    ("Mild fever yesterday, now gone.", "fever", "present", "resolved"),   # status is what is said; when is separate
    ("Not coughing anymore.", "cough", "absent", "resolved"),
    ("Had a fever for two days, it's gone now.", "fever", "present", "resolved"),  # "gone" clause → previous clause
    ("My cough is a bit better.", "cough", "present", "current"),          # a bit better is not gone
    ("My cough cleared up and then came back worse.", "cough", "present", "current"),  # came back → current
    ("Felt better for two days, then the cough came back.", "cough", "present", "current"),
])
def test_temporality(text, symptom, status, temporality):
    assert context(text)[symptom][0] == status
    assert context(text)[symptom][2] == temporality


def test_same_status_prefers_the_users_current_mention():
    assert context("I used to get short of breath, and now I'm short of breath again.")[
        "shortness_of_breath"] == ("present", "self", "current")


def test_status_priority_still_comes_first():
    # present (in the past) beats absent (now): status keeps the v2 merge rule.
    assert context("No fever now, but I had a fever last month.")["fever"] == ("present", "self", "past")


def test_temperature_reading_gets_context():
    assert context("My son's temp was 38.9.")["fever"] == ("present", "family", "current")


def test_context_development_set():
    # Development data for v3 (rules were tuned on it). English part only.
    report = evaluate(english_cases(load_cases(FIXTURES / "symptom_context_dev.jsonl")))
    assert report.attribute_accuracy("experiencer") == 1.0
    assert report.attribute_accuracy("temporality") == 1.0
    assert report.exact_sentences == 20


# ----- v4: one test per new mechanism (docs/germ-detective/symptom-extractor-v4.md §4) -----

@pytest.mark.parametrize("text, expected", [
    ("Cough? Nah, not really.", {"cough": "absent"}),                 # answer after a question
    ("Headache? Yep.", {"headache": "present"}),
    ("My throat is sore, maybe.", {"sore_throat": "uncertain"}),      # hedge after a comma
    ("Fever? Nope.", {"fever": "absent"}),
    ("Fever, no.", {"fever": "present"}),     # deliberately strict: a bare "no" counts only after a question mark
])
def test_answers_and_hedges_change_the_previous_clause(text, expected):
    assert statuses(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Haven't stopped coughing.", {"cough": "present"}),
    ("Paracetamol gives no relief for my headache.", {"headache": "present"}),
    ("It feels as if my chest is tight.", {"chest_pain": "present"}),  # "as if" is not hypothetical
])
def test_pseudo_cues_do_not_change_status(text, expected):
    assert statuses(text) == expected


@pytest.mark.parametrize("text, symptom, status", [
    ("It isn't my chest that hurts, it's my back.", "chest_pain", "absent"),
    ("I wouldn't call it a sore throat.", "sore_throat", "absent"),
    ("My nose isn't running.", "runny_nose", "absent"),
    ("My son is not eating and has a fever.", "fever", "present"),    # "is not" only negates inside a gap
    ("Could be the start of a cough.", "cough", "uncertain"),
    ("What if my lips turn blue?", "bluish_lips", "uncertain"),       # hypothetical → uncertain, still a warning
])
def test_v4_status_cues(text, symptom, status):
    assert statuses(text)[symptom] == status


@pytest.mark.parametrize("text, symptom", [
    ("cant breathe", "trouble_breathing"),            # missing apostrophe
    ("Dont have a fever", "fever"),
    ("stuffed-up nose", "runny_nose"),                # hyphen = space
])
def test_normalisation(text, symptom):
    assert symptom in statuses(text)
    assert statuses("Dont have a fever")["fever"] == "absent"


@pytest.mark.parametrize("text, symptom, temporality", [
    ("Cough's gone.", "cough", "resolved"),
    ("Cough hasn't stopped.", "cough", "current"),                  # "stopped" inside "hasn't stopped"
    ("My son's lips have gone purple.", "bluish_lips", "current"),  # a colour change, not "gone"
    ("I had chest pain back in 2019.", "chest_pain", "past"),
    ("I've had a cough since 2024.", "cough", "current"),           # a year after "since" is an onset
])
def test_v4_temporality(text, symptom, temporality):
    assert context(text)[symptom][2] == temporality


def test_person_inside_the_symptom_phrase_counts():
    assert context("She's drowsy and we can't wake her.")["hard_to_wake"][1] == "other"


@pytest.mark.parametrize("text, unsupported", [
    ("I have a fever", False), ("Fièvre légère, café", False),   # accented Latin letters are fine
    ("我發燒", True), ("у меня жар", True), ("fever 🤒 38.5", False),
])
def test_unsupported_letters_are_flagged(text, unsupported):
    assert extract(text).unsupported_text is unsupported


def test_v4_development_set():
    """v4 was tuned on this set, so this is a regression floor, not an accuracy estimate."""
    report = evaluate(load_cases(FIXTURES / "symptom_dev_v4_en.jsonl"))
    assert report.red_flag_recall == 1.0, report.failures
    assert report.exact_sentences == report.sentences, report.failures
