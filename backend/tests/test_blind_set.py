"""The blind set must not change after it was frozen (traceability for docs/germ-detective/blind-benchmark.md).

On purpose there is NO accuracy threshold here: a threshold would invite tuning the rules
until the blind set passes, which would make it development data.
"""

import hashlib
import json
from pathlib import Path

BLIND = Path(__file__).parent / "fixtures" / "blind"


def test_blind_set_is_unchanged():
    manifest = json.loads((BLIND / "MANIFEST.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256((BLIND / manifest["file"]).read_bytes()).hexdigest()
    assert digest == manifest["sha256"], "the blind set was edited after it was frozen"


def test_blind_set_is_well_formed():
    lines = (BLIND / "symptom_blind_v1.jsonl").read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines]
    assert len(cases) == 100
    for case in cases:
        for name in ("experiencer", "temporality"):
            assert set(case[name]) <= set(case["expected"]), case["id"]


def test_blind_v2_is_pending_or_frozen():
    """Blind v2 must be written after the v4 freeze by an independent author. Until then it is
    recorded as pending, with no data file; once written, its hash must match."""
    manifest = json.loads((BLIND.parent / "blind_v2" / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["rules_frozen_before_writing"]["rules_version"] == "v4"
    if manifest["file"] is None:
        assert manifest["status"] == "Independent Validation Pending"
    else:
        digest = hashlib.sha256((BLIND.parent / "blind_v2" / manifest["file"]).read_bytes()).hexdigest()
        assert digest == manifest["sha256"], "blind set v2 was edited after it was frozen"
