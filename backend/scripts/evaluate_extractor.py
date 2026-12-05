"""Measure the symptom extractor against tests/fixtures/symptom_eval.jsonl.

Run from backend/:  python -m scripts.evaluate_extractor
Each sentence has 20 symptom slots. A slot not listed under "expected" should be
"unknown". "duration_days" is checked only when the key is present (null means
"no duration should be found").

Note: the evaluation set was written alongside the rules, so it is a development
set, not a held-out test. Real-world accuracy will be lower.
"""

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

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


def evaluate(cases: list[dict]) -> Report:
    report = Report()
    for case in cases:
        result = extract(case["text"])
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
        report.sentences += 1
        report.exact_sentences += sentence_ok
    return report


def main() -> None:
    report = evaluate(load_cases())
    print(f"Sentences fully correct : {report.exact_sentences}/{report.sentences}")
    print(f"Present precision       : {report.present_precision:.3f}")
    print(f"Present recall          : {report.present_recall:.3f}")
    print(f"Negation (absent) acc.  : {report.absent_accuracy:.3f} ({report.absent_correct}/{report.absent_total})")
    print(f"Uncertain accuracy      : {report.uncertain_accuracy:.3f} "
          f"({report.uncertain_correct}/{report.uncertain_total})")
    print(f"Duration accuracy       : {report.duration_accuracy:.3f} "
          f"({report.duration_correct}/{report.duration_total})")
    print(f"Red-flag recall         : {report.red_flag_recall:.3f} ({report.red_flag_caught}/{report.red_flag_total})")
    print("\nFailures:" if report.failures else "\nNo failures.")
    for line in report.failures:
        print("  " + line)


if __name__ == "__main__":
    main()
