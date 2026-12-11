"""The archived rule versions are the evidence behind published numbers: they must stay byte-identical
and must still reproduce those numbers (docs/germ-detective/blind-benchmark.md)."""

from pathlib import Path

import pytest

from research.extractor_versions import load_extractor, verify
from scripts.evaluate_extractor import evaluate, load_cases

BLIND_V1 = load_cases(Path(__file__).parent / "fixtures" / "blind" / "symptom_blind_v1.jsonl")


@pytest.mark.parametrize("version", ["v2", "v3"])
def test_archived_files_match_the_manifest_hashes(version):
    verify(version)   # raises on any edit


def test_v3_reproduces_its_published_blind_v1_result():
    report = evaluate(BLIND_V1, load_extractor("v3").extract)
    assert (report.exact_sentences, report.status_exact_sentences) == (56, 63)
    assert (report.red_flag_caught, report.red_flag_total) == (11, 30)


def test_loading_an_archive_leaves_the_live_lexicon_in_place():
    import services
    from services import symptom_lexicon
    load_extractor("v3")
    assert services.symptom_lexicon is symptom_lexicon
    assert "fever" in symptom_lexicon.SYMPTOM_TERMS and isinstance(symptom_lexicon.NEGATION_CUES, list)
