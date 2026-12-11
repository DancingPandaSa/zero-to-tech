"""Full benchmark of extractor versions on English data, with one set of metric definitions.

Run from backend/:  python -m scripts.benchmark_extractor [--versions v3 v4] [--details]
Input:   the English part of every fixture file; the live extractor (v4) and archived versions
         (research/extractor_versions/).
Process: every sentence × each of the 20 symptoms is one slot. Gold is the annotated status or
         "unknown"; the prediction is the extractor's status or "unknown".
Output:  a Markdown report on stdout (saved under docs/germ-detective/benchmarks/).

Definitions (docs/germ-detective/benchmark-v4.md §2):
- Present P/R/F1: positive = "present". Micro = pooled over all slots; macro = mean of the
  per-symptom F1 over symptoms with at least one gold "present".
- FPR = FP / (FP + TN) and FNR = FN / (TP + FN) for "present".
- Negation / uncertainty accuracy = gold absent (uncertain) slots predicted absent (uncertain);
  precision = predicted absent (uncertain) slots that are gold absent (uncertain).
- Warning sign: a red-flag slot that is present or uncertain (the statuses that trigger triage).
- Experiencer / temporality: scored on gold-mentioned symptoms the extractor found.
- Sentence accuracy: every slot, attribute and (when annotated) duration right.
- Categories: explicit tags (v4 dev set) plus tags derived from the gold labels for every set.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from research.extractor_versions import load_extractor
from scripts.evaluate_extractor import ATTRIBUTE_DEFAULTS, english_cases, load_cases
from services import symptom_extractor
from services.symptom_lexicon import ALL_SYMPTOMS, RED_FLAGS

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
STATUSES = ("present", "absent", "uncertain", "unknown")
TRIGGERING = ("present", "uncertain")

# (name, file, how each version may use it). Order = report order.
DATASETS = [
    ("dev-v1", FIXTURES / "symptom_eval.jsonl", "tuned on by v1–v4"),
    ("challenge", FIXTURES / "symptom_challenge.jsonl", "tuned on by v2–v4"),
    ("context-dev", FIXTURES / "symptom_context_dev.jsonl", "tuned on by v3–v4"),
    ("blind-v1", FIXTURES / "blind" / "symptom_blind_v1.jsonl", "blind for v3; development reference for v4"),
    ("dev-v4", FIXTURES / "symptom_dev_v4_en.jsonl", "unseen by v3; tuned on by v4"),
]


@dataclass
class Scores:
    sentences: int = 0
    exact: int = 0
    status_exact: int = 0
    status: Counter = field(default_factory=Counter)             # (gold, predicted) → count
    per_symptom: dict = field(default_factory=lambda: defaultdict(Counter))   # symptom → tp/fp/fn
    warning: Counter = field(default_factory=Counter)            # tp / fp / fn
    warning_misses: list = field(default_factory=list)
    warning_false_alarms: list = field(default_factory=list)
    attributes: dict = field(default_factory=lambda: {name: Counter() for name in ATTRIBUTE_DEFAULTS})
    categories: dict = field(default_factory=lambda: defaultdict(Counter))   # tag → sentences / exact


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _f1(p: float | None, r: float | None) -> float | None:
    return None if p is None or r is None or p + r == 0 else 2 * p * r / (p + r)


def derived_tags(case: dict) -> set[str]:
    gold = case["expected"]
    tags = {"all"}
    if not gold:
        tags.add("gold:no-symptom")
    if "absent" in gold.values():
        tags.add("gold:negation")
    if "uncertain" in gold.values():
        tags.add("gold:uncertainty")
    if any(s in RED_FLAGS and v in TRIGGERING for s, v in gold.items()):
        tags.add("gold:warning-sign")
    if set(case.get("experiencer", {}).values()) - {"self"}:
        tags.add("gold:family-or-other")
    if set(case.get("temporality", {}).values()) - {"current"}:
        tags.add("gold:past-or-resolved")
    return tags | {f"tag:{tag}" for tag in case.get("categories", [])}


def score(cases: list[dict], extract) -> Scores:
    scores = Scores()
    for case in cases:
        result = extract(case["text"])
        findings = result.findings
        status_ok = True
        for symptom in ALL_SYMPTOMS:
            gold = case["expected"].get(symptom, "unknown")
            got = findings[symptom].status if symptom in findings else "unknown"
            scores.status[gold, got] += 1
            status_ok &= gold == got
            counts = scores.per_symptom[symptom]
            counts["tp"] += gold == "present" and got == "present"
            counts["fp"] += gold != "present" and got == "present"
            counts["fn"] += gold == "present" and got != "present"
            if symptom in RED_FLAGS:
                want, have = gold in TRIGGERING, got in TRIGGERING
                scores.warning["tp"] += want and have
                if want and not have:
                    scores.warning["fn"] += 1
                    scores.warning_misses.append(f"{case['id']} {symptom} ({gold}→{got}) | {case['text']}")
                if have and not want:
                    scores.warning["fp"] += 1
                    scores.warning_false_alarms.append(f"{case['id']} {symptom} ({gold}→{got}) | {case['text']}")
        attributes_ok = True
        for name, default in ATTRIBUTE_DEFAULTS.items():
            if name not in case:
                continue
            for symptom in case["expected"]:
                if symptom in findings:
                    want = case[name].get(symptom, default)
                    got = getattr(findings[symptom], name, default)
                    scores.attributes[name][want, got] += 1
                    attributes_ok &= want == got
        duration_ok = "duration_days" not in case or result.duration_days == case["duration_days"]
        exact = status_ok and attributes_ok and duration_ok
        scores.sentences += 1
        scores.status_exact += status_ok
        scores.exact += exact
        for tag in derived_tags(case):
            scores.categories[tag]["sentences"] += 1
            scores.categories[tag]["exact"] += exact
    return scores


def summary(s: Scores) -> dict[str, float | int | None]:
    tp = sum(c["tp"] for c in s.per_symptom.values())
    fp = sum(c["fp"] for c in s.per_symptom.values())
    fn = sum(c["fn"] for c in s.per_symptom.values())
    slots = s.sentences * len(ALL_SYMPTOMS)
    tn = slots - tp - fp - fn
    p, r = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    per_symptom_f1 = [_f1(_ratio(c["tp"], c["tp"] + c["fp"]), _ratio(c["tp"], c["tp"] + c["fn"]))
                      for c in s.per_symptom.values() if c["tp"] + c["fn"]]
    per_symptom_f1 = [0.0 if value is None else value for value in per_symptom_f1]

    def gold_total(label): return sum(n for (g, _), n in s.status.items() if g == label)
    def pred_total(label): return sum(n for (_, h), n in s.status.items() if h == label)
    w = s.warning
    out = {
        "sentences": s.sentences, "slots": slots,
        "sentence_accuracy": _ratio(s.exact, s.sentences), "exact": s.exact,
        "status_sentence_accuracy": _ratio(s.status_exact, s.sentences), "status_exact": s.status_exact,
        "present_tp": tp, "present_fp": fp, "present_fn": fn, "present_tn": tn,
        "precision_micro": p, "recall_micro": r, "f1_micro": _f1(p, r),
        "f1_macro": sum(per_symptom_f1) / len(per_symptom_f1) if per_symptom_f1 else None,
        "fpr": _ratio(fp, fp + tn), "fnr": _ratio(fn, tp + fn),
        "absent_gold": gold_total("absent"), "absent_correct": s.status["absent", "absent"],
        "absent_pred": pred_total("absent"),
        "uncertain_gold": gold_total("uncertain"), "uncertain_correct": s.status["uncertain", "uncertain"],
        "uncertain_pred": pred_total("uncertain"),
        "warning_tp": w["tp"], "warning_fp": w["fp"], "warning_fn": w["fn"],
        "warning_recall": _ratio(w["tp"], w["tp"] + w["fn"]), "warning_precision": _ratio(w["tp"], w["tp"] + w["fp"]),
    }
    out["negation_accuracy"] = _ratio(out["absent_correct"], out["absent_gold"])
    out["negation_precision"] = _ratio(out["absent_correct"], out["absent_pred"])
    out["uncertainty_accuracy"] = _ratio(out["uncertain_correct"], out["uncertain_gold"])
    out["uncertainty_precision"] = _ratio(out["uncertain_correct"], out["uncertain_pred"])
    for name, default in ATTRIBUTE_DEFAULTS.items():
        counts = s.attributes[name]
        scored = sum(counts.values())
        non_default = sum(n for (want, _), n in counts.items() if want != default)
        caught = sum(n for (want, got), n in counts.items() if want == got != default)
        out[f"{name}_correct"] = sum(n for (want, got), n in counts.items() if want == got)
        out[f"{name}_scored"] = scored
        out[f"{name}_non_default_caught"], out[f"{name}_non_default"] = caught, non_default
    return out


# ----- report -----------------------------------------------------------------

def _fmt(value) -> str:
    return "–" if value is None else f"{value:.3f}" if isinstance(value, float) else str(value)


def _frac(numerator: int, denominator: int) -> str:
    return f"{numerator}/{denominator}" if denominator else "–"


SUMMARY_ROWS = [
    ("Sentence accuracy (all fields)", lambda m: _frac(m["exact"], m["sentences"])),
    ("Sentence accuracy (status only)", lambda m: _frac(m["status_exact"], m["sentences"])),
    ("Present precision (micro)", lambda m: _fmt(m["precision_micro"])),
    ("Present recall (micro)", lambda m: _fmt(m["recall_micro"])),
    ("Present F1 (micro)", lambda m: _fmt(m["f1_micro"])),
    ("Present F1 (macro over symptoms)", lambda m: _fmt(m["f1_macro"])),
    ("False positive rate (present)", lambda m: f"{_fmt(m['fpr'])} ({m['present_fp']}/{m['present_fp'] + m['present_tn']})"),
    ("False negative rate (present)", lambda m: f"{_fmt(m['fnr'])} ({m['present_fn']}/{m['present_tp'] + m['present_fn']})"),
    ("Negation accuracy", lambda m: _frac(m["absent_correct"], m["absent_gold"])),
    ("Negation precision", lambda m: _frac(m["absent_correct"], m["absent_pred"])),
    ("Uncertainty accuracy", lambda m: _frac(m["uncertain_correct"], m["uncertain_gold"])),
    ("Uncertainty precision", lambda m: _frac(m["uncertain_correct"], m["uncertain_pred"])),
    ("**Warning-sign recall**", lambda m: _frac(m["warning_tp"], m["warning_tp"] + m["warning_fn"])),
    ("Warning-sign precision", lambda m: _frac(m["warning_tp"], m["warning_tp"] + m["warning_fp"])),
    ("Experiencer accuracy (found symptoms)", lambda m: _frac(m["experiencer_correct"], m["experiencer_scored"])),
    ("… family/other recall", lambda m: _frac(m["experiencer_non_default_caught"], m["experiencer_non_default"])),
    ("Temporality accuracy (found symptoms)", lambda m: _frac(m["temporality_correct"], m["temporality_scored"])),
    ("… past/resolved recall", lambda m: _frac(m["temporality_non_default_caught"], m["temporality_non_default"])),
]


def _matrix(title: str, counts: Counter, labels: tuple[str, ...]) -> list[str]:
    lines = [f"{title} (rows = gold, columns = predicted)", "",
             "| gold \\ predicted | " + " | ".join(labels) + " |", "|---" * (len(labels) + 1) + "|"]
    lines += [f"| {gold} | " + " | ".join(str(counts[gold, got]) for got in labels) + " |" for gold in labels]
    return lines + [""]


def report(versions: list[str], details: bool) -> str:
    extractors = {version: (symptom_extractor.extract if version == "v4" else load_extractor(version).extract)
                  for version in versions}
    lines = ["# Extractor benchmark (English data only)", "",
             f"Versions: {', '.join(versions)} (live rules: {symptom_extractor.RULES_VERSION}). "
             "Definitions: docs/germ-detective/benchmark-v4.md §2.", ""]
    all_scores = {}
    for name, path, usage in DATASETS:
        cases = english_cases(load_cases(path))
        all_scores[name] = {version: score(cases, extract) for version, extract in extractors.items()}
        metrics = {version: summary(s) for version, s in all_scores[name].items()}
        lines += [f"## {name} — {len(cases)} sentences × {len(ALL_SYMPTOMS)} symptoms ({path.name}; {usage})", "",
                  "| Metric | " + " | ".join(versions) + " |", "|---" * (len(versions) + 1) + "|"]
        lines += [f"| {label} | " + " | ".join(row(metrics[v]) for v in versions) + " |" for label, row in SUMMARY_ROWS]
        lines.append("")
        if details:
            lines += _details(all_scores[name], versions)
    return "\n".join(lines)


def _details(scores: dict[str, Scores], versions: list[str]) -> list[str]:
    lines = []
    for version in versions:
        s = scores[version]
        lines += [f"### {version} details", ""]
        lines += _matrix("Status confusion matrix", s.status, STATUSES)
        for name, labels in (("experiencer", ("self", "family", "other")), ("temporality", ("current", "past", "resolved"))):
            if sum(s.attributes[name].values()):
                lines += _matrix(f"{name.capitalize()} confusion matrix", s.attributes[name], labels)
        lines += ["Per symptom (present): support / TP / FP / FN / F1", "",
                  "| Symptom | support | TP | FP | FN | F1 |", "|---|---|---|---|---|---|"]
        for symptom in ALL_SYMPTOMS:
            c = s.per_symptom[symptom]
            support = c["tp"] + c["fn"]
            if support or c["fp"]:
                f1 = _f1(_ratio(c["tp"], c["tp"] + c["fp"]), _ratio(c["tp"], support))
                lines.append(f"| {symptom}{' ⚠' if symptom in RED_FLAGS else ''} | {support} | {c['tp']} | "
                             f"{c['fp']} | {c['fn']} | {_fmt(f1)} |")
        lines += ["", "Sentence accuracy per category", "", "| Category | exact / sentences |", "|---|---|"]
        lines += [f"| {tag} | {c['exact']}/{c['sentences']} |" for tag, c in sorted(s.categories.items())]
        lines += ["", f"Warning signs missed ({len(s.warning_misses)}):", ""]
        lines += [f"- {line}" for line in s.warning_misses] or ["- none"]
        lines += ["", f"Warning-sign false alarms ({len(s.warning_false_alarms)}):", ""]
        lines += [f"- {line}" for line in s.warning_false_alarms] or ["- none"]
        lines.append("")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark extractor versions on the English fixtures.")
    parser.add_argument("--versions", nargs="+", default=["v3", "v4"], choices=["v2", "v3", "v4"])
    parser.add_argument("--details", action="store_true", help="confusion matrices, per symptom, per category, errors")
    args = parser.parse_args()
    print(report(args.versions, args.details))


if __name__ == "__main__":
    main()
