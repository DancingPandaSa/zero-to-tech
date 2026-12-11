"""Measure the symptom extractor against tests/fixtures/symptom_eval.jsonl.

Run from backend/:  python -m scripts.evaluate_extractor [path.jsonl]
Default: the development set. tests/fixtures/symptom_challenge.jsonl is the challenge set,
written and frozen before it was first run (see docs/germ-detective/error-analysis.md).
Each sentence has 20 symptom slots. A slot not listed under "expected" should be
"unknown". "duration_days" is checked only when the key is present (null means
"no duration should be found").

Cases with "experiencer" / "temporality" keys (v3 sets) are also scored on who has each
mentioned symptom and when; symptoms not listed there default to "self" / "current".
Those attributes are scored only for symptoms the extractor found: a missed symptom is
already counted by recall, and is reported separately as "not found".

Note: the evaluation set was written alongside the rules, so it is a development
set, not a held-out test. Real-world accuracy will be lower.

Since v4 the extractor reads English only. The older fixtures are bilingual and are kept unchanged
as historical data; english_cases() selects the English sentences. Full metrics (per symptom,
per category, confusion matrices, v3 vs v4): scripts/benchmark_extractor.py.
"""

import argparse
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from services.nlp.text import has_unsupported_letters
from services.symptom_extractor import extract
from services.symptom_lexicon import ALL_SYMPTOMS, RED_FLAGS

EVAL_PATH = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "symptom_eval.jsonl"
TRIGGERING = ("present", "uncertain")


@dataclass
class Report:
    sentences: int = 0
    exact_sentences: int = 0
    true_positive: Counter = field(default_factory=Counter)
    false_positive: Counter = field(default_factory=Counter)
    false_negative: Counter = field(default_factory=Counter)
    absent_total: int = 0
    absent_correct: int = 0
    uncertain_total: int = 0
    uncertain_correct: int = 0
    duration_total: int = 0
    duration_correct: int = 0
    red_flag_total: int = 0
    red_flag_caught: int = 0
    status_exact_sentences: int = 0       # statuses (and duration) only, comparable with v1/v2
    attribute_sentences: int = 0          # sentences annotated with experiencer / temporality
    attributes: dict[str, Counter] = field(default_factory=lambda: {"experiencer": Counter(), "temporality": Counter()})
    failures: list[str] = field(default_factory=list)

    @staticmethod
    def _ratio(numerator: int, denominator: int) -> float:
        return numerator / denominator if denominator else 1.0

    @property
    def present_precision(self) -> float:
        tp = sum(self.true_positive.values())
        return self._ratio(tp, tp + sum(self.false_positive.values()))

    @property
    def present_recall(self) -> float:
        tp = sum(self.true_positive.values())
        return self._ratio(tp, tp + sum(self.false_negative.values()))

    @property
    def present_f1(self) -> float:
        p, r = self.present_precision, self.present_recall
        return 2 * p * r / (p + r) if p + r else 0.0

    def attribute_accuracy(self, name: str) -> float:
        counts = self.attributes[name]
        return self._ratio(counts["correct"], counts["scored"])

    def attribute_non_default_recall(self, name: str) -> float:
        counts = self.attributes[name]
        return self._ratio(counts["non_default_caught"], counts["non_default"])

    @property
    def absent_accuracy(self) -> float:
        return self._ratio(self.absent_correct, self.absent_total)

    @property
    def uncertain_accuracy(self) -> float:
        return self._ratio(self.uncertain_correct, self.uncertain_total)

    @property
    def duration_accuracy(self) -> float:
        return self._ratio(self.duration_correct, self.duration_total)

    @property
    def red_flag_recall(self) -> float:
        return self._ratio(self.red_flag_caught, self.red_flag_total)


def load_cases(path: Path = EVAL_PATH) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def english_cases(cases: list[dict]) -> list[dict]:
    """The English sentences of a (possibly bilingual, historical) case file."""
    return [case for case in cases if not has_unsupported_letters(case["text"])]


ATTRIBUTE_DEFAULTS = {"experiencer": "self", "temporality": "current"}


def _score_attributes(report: Report, case: dict, findings: dict) -> bool:
    """Score who/when for every mentioned symptom; True when all found ones are right."""
    all_right = True
    for name, default in ATTRIBUTE_DEFAULTS.items():
        if name not in case:
            continue
        counts = report.attributes[name]
        for symptom, status in case["expected"].items():
            want = case[name].get(symptom, default)
            counts["non_default"] += want != default
            finding = findings.get(symptom)
            if finding is None:
                counts["not_found"] += 1
                continue
            got = getattr(finding, name, default)   # extractors without the attribute say the default
            counts["scored"] += 1
            if got == want:
                counts["correct"] += 1
                counts["non_default_caught"] += want != default
            else:
                all_right = False
                report.failures.append(f"{case['id']} {symptom} {name}: expected {want}, got {got} | {case['text']}")
    return all_right


def evaluate(cases: list[dict], extractor: Callable = extract) -> Report:
    """`extractor` takes text and returns an object with .findings and .duration_days
    (scripts/compare_medspacy.py passes a medspaCy-based one)."""
    report = Report()
    for case in cases:
        result = extractor(case["text"])
        predicted = {s: f.status for s, f in result.findings.items()}
        sentence_ok = True
        for symptom in ALL_SYMPTOMS:
            want = case["expected"].get(symptom, "unknown")
            got = predicted.get(symptom, "unknown")
            if want == "present" and got == "present":
                report.true_positive[symptom] += 1
            elif got == "present":
                report.false_positive[symptom] += 1
            elif want == "present":
                report.false_negative[symptom] += 1
            if want == "absent":
                report.absent_total += 1
                report.absent_correct += got == "absent"
            if want == "uncertain":
                report.uncertain_total += 1
                report.uncertain_correct += got == "uncertain"
            if symptom in RED_FLAGS and want in TRIGGERING:
                report.red_flag_total += 1
                report.red_flag_caught += got in TRIGGERING
            if want != got:
                sentence_ok = False
                report.failures.append(f"{case['id']} {symptom}: expected {want}, got {got} | {case['text']}")
        if "duration_days" in case:
            report.duration_total += 1
            if result.duration_days == case["duration_days"]:
                report.duration_correct += 1
            else:
                sentence_ok = False
                report.failures.append(f"{case['id']} duration: expected {case['duration_days']}, "
                                       f"got {result.duration_days} | {case['text']}")
        annotated = any(name in case for name in ATTRIBUTE_DEFAULTS)
        attributes_ok = _score_attributes(report, case, result.findings) if annotated else True
        report.sentences += 1
        report.attribute_sentences += annotated
        report.status_exact_sentences += sentence_ok
        report.exact_sentences += sentence_ok and attributes_ok
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the symptom extractor on a JSONL case file.")
    parser.add_argument("cases", nargs="?", type=Path, default=EVAL_PATH)
    cases = load_cases(parser.parse_args().cases)
    english = english_cases(cases)
    if len(english) < len(cases):
        print(f"Skipped {len(cases) - len(english)} non-English (historical) sentences; scoring {len(english)}.\n")
    report = evaluate(english)
    print(f"Sentences fully correct : {report.exact_sentences}/{report.sentences}")
    if report.attribute_sentences:
        print(f"  … statuses only       : {report.status_exact_sentences}/{report.sentences}")
    print(f"Present precision       : {report.present_precision:.3f}")
    print(f"Present recall          : {report.present_recall:.3f}")
    print(f"Present F1              : {report.present_f1:.3f}")
    print(f"Negation (absent) acc.  : {report.absent_accuracy:.3f} ({report.absent_correct}/{report.absent_total})")
    print(f"Uncertain accuracy      : {report.uncertain_accuracy:.3f} "
          f"({report.uncertain_correct}/{report.uncertain_total})")
    print(f"Duration accuracy       : {report.duration_accuracy:.3f} "
          f"({report.duration_correct}/{report.duration_total})")
    print(f"Red-flag recall         : {report.red_flag_recall:.3f} ({report.red_flag_caught}/{report.red_flag_total})")
    for name in ATTRIBUTE_DEFAULTS:
        counts = report.attributes[name]
        if counts["scored"] or counts["not_found"]:
            print(f"{name.capitalize():<12} accuracy : {report.attribute_accuracy(name):.3f} "
                  f"({counts['correct']}/{counts['scored']} found symptoms; {counts['not_found']} not found)")
            print(f"  … non-default recall  : {report.attribute_non_default_recall(name):.3f} "
                  f"({counts['non_default_caught']}/{counts['non_default']})")
    print("\nFailures:" if report.failures else "\nNo failures.")
    for line in report.failures:
        print("  " + line)


if __name__ == "__main__":
    main()
