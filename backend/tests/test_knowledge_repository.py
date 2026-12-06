import copy
import json

import pytest
from pydantic import ValidationError

from repositories.knowledge_repository import DEFAULT_KNOWLEDGE_PATH, load_knowledge

RAW = json.loads(DEFAULT_KNOWLEDGE_PATH.read_text(encoding="utf-8"))


def write(tmp_path, data):
    path = tmp_path / "knowledge.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_shipped_file_is_valid():
    knowledge = load_knowledge()
    assert knowledge.red_flags
    assert all(str(source.url).startswith("https://") for source in knowledge.sources.values())


def test_unknown_source_id_is_rejected(tmp_path):
    data = copy.deepcopy(RAW)
    data["redFlags"][0]["sourceWording"][0]["sourceId"] = "made_up"
    with pytest.raises(ValidationError, match="unknown source ids"):
        load_knowledge(write(tmp_path, data))


def test_red_flag_without_source_is_rejected(tmp_path):
    data = copy.deepcopy(RAW)
    data["redFlags"][0]["sourceWording"] = []
    with pytest.raises(ValidationError):
        load_knowledge(write(tmp_path, data))


def test_http_source_is_rejected(tmp_path):
    data = copy.deepcopy(RAW)
    data["sources"]["cdc_covid_symptoms"]["url"] = "http://www.cdc.gov/covid/"
    with pytest.raises(ValidationError, match="https"):
        load_knowledge(write(tmp_path, data))


def test_missing_or_empty_english_text_is_rejected(tmp_path):
    # Replaces the missing-translation test: English is now the only text, and extra keys are refused.
    for broken in ({}, {"en": ""}, {"en": "Trouble breathing", "zh-TW": "x"}):
        data = copy.deepcopy(RAW)
        data["redFlags"][0]["label"] = broken
        with pytest.raises(ValidationError):
            load_knowledge(write(tmp_path, data))


def test_red_flag_outside_lexicon_is_rejected(tmp_path):
    data = copy.deepcopy(RAW)
    data["redFlags"][0]["id"] = "not_a_symptom"
    with pytest.raises(ValidationError, match="not in the symptom lexicon"):
        load_knowledge(write(tmp_path, data))


def test_diagnostic_test_without_source_is_rejected(tmp_path):
    data = copy.deepcopy(RAW)
    data["tests"][0]["sourceWording"] = []
    with pytest.raises(ValidationError):
        load_knowledge(write(tmp_path, data))


def test_prevention_tip_with_unknown_source_is_rejected(tmp_path):
    data = copy.deepcopy(RAW)
    data["prevention"][0]["sourceWording"][0]["sourceId"] = "blog_post"
    with pytest.raises(ValidationError, match="unknown source ids"):
        load_knowledge(write(tmp_path, data))
