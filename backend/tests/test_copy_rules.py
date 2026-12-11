"""Backend text the user sees must not use the forbidden wording (docs/germ-detective/forbidden-copy.json)."""

import json
import re
from pathlib import Path

import pytest

from services import ui_text

RULES_PATH = Path(__file__).resolve().parents[2] / "docs" / "germ-detective" / "forbidden-copy.json"
KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "data" / "medical_knowledge.json"
PATTERNS = [(rule["id"], re.compile(rule["pattern"], re.IGNORECASE)) for rule in json.loads(RULES_PATH.read_text())["patterns"]]


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)


def user_facing_texts():
    yield from strings(ui_text.QUESTIONS)
    yield from strings(ui_text.LIMITATIONS)
    yield from strings(ui_text.DISCLAIMER)
    yield from strings(ui_text.UNSUPPORTED_LANGUAGE_NOTICE)
    knowledge = json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
    # Includes the verbatim CDC quotes too: anything shown on screen is checked.
    for key in ("triage", "tests", "prevention", "redFlags"):
        yield from strings({k: v for k, v in knowledge.items() if k == key})


TEXTS = [text for text in user_facing_texts() if text]


def test_there_is_text_to_check():
    assert len(TEXTS) > 50


@pytest.mark.parametrize("rule_id, pattern", PATTERNS, ids=[rule_id for rule_id, _ in PATTERNS])
def test_no_forbidden_wording(rule_id, pattern):
    offending = [text for text in TEXTS if pattern.search(text)]
    assert not offending, f"{rule_id}: {offending}"


@pytest.mark.parametrize("phrase", ["You are safe.", "No emergency detected.", "You're fine",
                                    "You don't need to see a doctor.", "Nothing to worry about", "All clear!"])
def test_reassuring_phrases_are_caught(phrase):
    # The rules themselves must catch the wording the safety brief bans.
    assert any(pattern.search(phrase) for _, pattern in PATTERNS), phrase


def test_safety_notice_states_the_four_limits():
    text = " ".join(ui_text.SAFETY_NOTICE)
    for required in ("can miss important symptoms", "cannot reliably tell how urgent",
                     "does not rule out a serious condition", "education and research only"):
        assert required in text
