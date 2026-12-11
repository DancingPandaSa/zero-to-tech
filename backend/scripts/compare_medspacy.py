"""Compare the rule-based extractor with medspaCy ConText on the English evaluation sentences.

Research only. medspaCy is not a backend dependency and does not support Chinese, and
it does not install on Python 3.14 here, so this runs in a separate Python 3.12 environment:

    uv venv --python 3.12 ../.venv-research && uv pip install --python ../.venv-research/bin/python medspacy
    ../.venv-research/bin/python -m scripts.compare_medspacy        # run from backend/

To compare only how negation and uncertainty are judged, medspaCy gets the same English
terms as our lexicon (TargetMatcher) and decides the status with its default ConText rules.
Duration is left out: it is not a ConText task, so "duration_days" is removed from every case.

The blind set (tests/fixtures/blind/) was tuned on by neither system, so it is the fairest
row. There medspaCy's FAMILY / HISTORICAL flags are also scored as experiencer "family" and
temporality "past"; it has no "other" person or "resolved" category, so those count as misses.
Results: docs/germ-detective/medspacy-benchmark.md.
"""

from dataclasses import dataclass, field
from pathlib import Path

import medspacy
from loguru import logger
from medspacy.ner import TargetRule

from scripts.evaluate_extractor import Report, evaluate, load_cases
from services import symptom_lexicon as lex
from services.symptom_extractor import extract

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
SETS = {
    "development (EN)": FIXTURES / "symptom_eval.jsonl",
    "challenge (EN)": FIXTURES / "symptom_challenge.jsonl",
    "blind v1 (EN)": FIXTURES / "blind" / "symptom_blind_v1.jsonl",
}
GAP_TOKENS = {lex.GAP: "{0,3}", lex.LONG_GAP: "{0,6}"}  # same limits as the English gaps in our rules
_STATUS_PRIORITY = {"present": 3, "uncertain": 2, "absent": 1}


@dataclass(frozen=True)
class SimpleFinding:
    status: str
    experiencer: str = "self"
    temporality: str = "current"


@dataclass
class SimpleResult:
    findings: dict[str, SimpleFinding] = field(default_factory=dict)
    duration_days: None = None


def _is_english(term: str) -> bool:
    return term.isascii()


def _token_pattern(nlp, term: str) -> list[dict]:
    """'throat ... sore' -> throat, 0–3 tokens of anything, sore."""
    pattern, rest = [], term
    while True:
        cut = min(((rest.find(marker), marker) for marker in GAP_TOKENS if marker in rest), default=None)
        part = rest if cut is None else rest[:cut[0]]
        pattern.extend({"LOWER": token.lower_} for token in nlp.tokenizer(part.strip()))
        if cut is None:
            return pattern
        pattern.append({"OP": GAP_TOKENS[cut[1]]})
        rest = rest[cut[0] + len(cut[1]):]


def build_pipeline():
    logger.disable("PyRuSH")  # its sentence splitter logs every sentence at DEBUG level
    nlp = medspacy.load()  # sentence splitter + target matcher + ConText (default rules)
    matcher = nlp.get_pipe("medspacy_target_matcher")
    rules = []
    for symptom, terms in lex.SYMPTOM_TERMS.items():
        for term in filter(_is_english, terms):
            if any(marker in term for marker in GAP_TOKENS):
                rules.append(TargetRule(term, symptom, pattern=_token_pattern(nlp, term)))
            else:
                rules.append(TargetRule(term, symptom))
    matcher.add(rules)
    return nlp, len(rules)


def medspacy_extractor(nlp):
    def run(text: str) -> SimpleResult:
        result = SimpleResult()
        for ent in nlp(text).ents:
            if ent._.is_negated:
                status = "absent"
            elif ent._.is_uncertain or ent._.is_hypothetical:
                status = "uncertain"
            else:
                status = "present"  # family / historical mentions still count, as in our annotations
            finding = SimpleFinding(status, "family" if ent._.is_family else "self",
                                    "past" if ent._.is_historical else "current")
            old = result.findings.get(ent.label_)
            if old is None or _STATUS_PRIORITY[status] > _STATUS_PRIORITY[old.status]:
                result.findings[ent.label_] = finding
        return result
    return run


def english_cases(path: Path) -> list[dict]:
    cases = [case for case in load_cases(path) if "-en-" in f"-{case['id']}"]
    return [{key: value for key, value in case.items() if key != "duration_days"} for case in cases]


def _attribute(report: Report, name: str) -> str:
    counts = report.attributes[name]
    if not (counts["scored"] or counts["not_found"]):
        return "—"
    return (f"{report.attribute_accuracy(name):.3f} · non-default "
            f"{counts['non_default_caught']}/{counts['non_default']}")


def _row(name: str, report: Report) -> str:
    return (f"| {name} | {report.status_exact_sentences}/{report.sentences} | {report.present_precision:.3f} | "
            f"{report.present_recall:.3f} | {report.present_f1:.3f} | "
            f"{report.absent_accuracy:.3f} ({report.absent_correct}/{report.absent_total}) | "
            f"{report.uncertain_accuracy:.3f} ({report.uncertain_correct}/{report.uncertain_total}) | "
            f"{report.red_flag_recall:.3f} ({report.red_flag_caught}/{report.red_flag_total}) | "
            f"{_attribute(report, 'experiencer')} | {_attribute(report, 'temporality')} |")


def main() -> None:
    nlp, rule_count = build_pipeline()
    print(f"medspaCy {medspacy.__version__}, {rule_count} English target rules from symptom_lexicon.py\n")
    print("| set / system | sentences (statuses) correct | present precision | present recall | present F1 | "
          "absent acc. | uncertain acc. | red-flag recall | experiencer | temporality |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    failures = {}
    for set_name, path in SETS.items():
        cases = english_cases(path)
        ours = evaluate(cases, extract)
        theirs = evaluate(cases, medspacy_extractor(nlp))
        print(_row(f"{set_name} · rules", ours))
        print(_row(f"{set_name} · medspaCy", theirs))
        failures[set_name] = (set(ours.failures), set(theirs.failures))
    for set_name, (ours, theirs) in failures.items():
        print(f"\n## {set_name}: wrong only with medspaCy ({len(theirs - ours)})")
        for line in sorted(theirs - ours):
            print("  " + line)
        print(f"\n## {set_name}: wrong only with our rules ({len(ours - theirs)})")
        for line in sorted(ours - theirs):
            print("  " + line)


if __name__ == "__main__":
    main()
