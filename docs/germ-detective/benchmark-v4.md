# Extractor benchmark: v3 vs v4 (English)

**Bottom line.** v4 is better than v3 on every English set where they can be compared fairly. But **no independent measurement of v4 exists yet**: every v4 number below comes from data that guided v4 in some way. The honest v4 estimate on genuinely new text will be lower. Blind v2 is **Independent Validation Pending**.

Raw output (all metrics, confusion matrices, per symptom, per category, every warning-sign miss and false alarm, v2/v3/v4): [benchmarks/benchmark-v4-raw.md](benchmarks/benchmark-v4-raw.md).
Reproduce from `backend/`: `python -m scripts.benchmark_extractor --versions v2 v3 v4 --details`

## 1. What each dataset can and cannot tell us

| Dataset | English sentences | Author | Relationship to v4 | What a v4 score here means |
|---|---|---|---|---|
| dev-v1 (`symptom_eval.jsonl`) | 60 | same agent | tuned on since v1 | **Regression** check only |
| challenge (`symptom_challenge.jsonl`) | 30 | same agent | tuned on since v2 | **Regression** check only |
| context-dev (`symptom_context_dev.jsonl`) | 20 | same agent | tuned on since v3 | **Regression** check only |
| blind-v1 (`blind/symptom_blind_v1.jsonl`) | 50 | same agent | its error **categories** guided v4 | **Historical / contaminated** reference. Blind for v3 only |
| dev-v4 (`symptom_dev_v4_en.jsonl`) | 111 | same agent | v4 was tuned on it | **Development** fit; for v3 it is unseen data |
| blind-v2 | — | must be independent | written after the freeze | **Independent: pending** |

The old bilingual benchmark (v3 on 100 sentences) is **not** compared with these English-only numbers. All rows below use the English sentences only and the same metric code for every version.

## 2. Metric definitions

- **Slot:** one sentence × one of the 20 symptoms. Gold = annotated status, or `unknown` if not annotated.
- **Present precision / recall / F1:** positive = `present`. *Micro* pools all slots; *macro* averages per-symptom F1 over symptoms with at least one gold `present`.
- **False positive rate** = FP / (FP + TN) for `present`; **false negative rate** = FN / (TP + FN).
- **Negation accuracy:** gold `absent` slots predicted `absent`. **Negation precision:** predicted `absent` slots that are gold `absent`. Same for uncertainty.
- **Warning sign:** a red-flag slot that is `present` or `uncertain` (the statuses that trigger the banner). Recall and precision on that.
- **Experiencer / temporality accuracy:** over gold-mentioned symptoms the extractor found (missed ones already count in recall). "Family/other recall" and "past/resolved recall" count non-default values only. *This differs from v3's `evaluate_extractor` report, which also counted symptoms that were not found, so v3's blind-v1 report shows 10/14 where this shows 10/11.*
- **Sentence accuracy:** every slot, every attribute and (when annotated) duration correct.

## 3. Results

### 3.1 Regression (tuned data): nothing got worse

| Set | Sentence accuracy v3 → v4 | Present F1 (micro) v3 → v4 | Warning-sign recall v3 → v4 | False positive rate v3 → v4 |
|---|---|---|---|---|
| dev-v1 (60) | 58 → **59** | 0.994 → 1.000 | 18/18 → 18/18 | 0/1120 → 0/1120 |
| challenge (30) | 28 → 28 | 0.958 → 0.958 | 10/10 → 10/10 | 0/563 → 0/563 |
| context-dev (20) | 20 → 20 | 1.000 → 1.000 | 3/3 → 3/3 | 0/375 → 0/375 |

Every sentence v3 got right, v4 also gets right (checked sentence by sentence: zero new failures).

### 3.2 Historical reference: blind v1, English (contaminated for v4)

| Metric | v3 (genuinely blind) | v4 (not blind) |
|---|---|---|
| Sentence accuracy | 28/50 | 42/50 |
| Present P / R / F1 (micro) | 0.907 / 0.750 / 0.821 | 1.000 / 0.904 / 0.949 |
| Present F1 (macro) | 0.593 | 0.829 |
| False negative rate | 13/52 | 5/52 |
| False positive rate | 4/948 | 0/948 |
| Negation accuracy / precision | 7/12 · 7/7 | 10/12 · 10/10 |
| Uncertainty accuracy / precision | 4/6 · 4/4 | 6/6 · 6/6 |
| **Warning-sign recall / precision** | **6/15** · 6/6 | **11/15** · 11/11 |
| Experiencer accuracy · family/other recall | 53/54 · 10/11 | 63/63 · 12/12 |
| Temporality accuracy · past/resolved recall | 50/54 · 4/8 | 62/63 · 8/9 |

The v4 column overstates real performance. It shows the error categories were addressed, not how well v4 generalises.

### 3.3 Development: dev v4 (v3 unseen, v4 tuned)

| Metric | v3 | v4 |
|---|---|---|
| Sentence accuracy | 31/111 | 111/111 |
| Present F1 (micro / macro) | 0.592 / 0.334 | 1.000 / 1.000 |
| False negative rate | 53/103 | 0/103 |
| Warning-sign recall | **5/32** | 32/32 |
| Family/other recall · past/resolved recall | 1/11 · 4/10 | 23/23 · 12/12 |

For **v3** this is a fair out-of-sample test of everyday, AU/US and clinical English, and it confirms the blind-v1 finding: v3 misses most informal warning-sign phrasing. For **v4**, 111/111 only shows the rules fit their own development data.

v3 per category on dev-v4 (sentences fully right): synonym 0/10, typo 0/5, medical terms 0/5, AU/UK slang 3/19, other person 0/7, family 2/16, hypothetical 0/2, warning sign 2/35, out of scope 3/3.

### 3.4 Independent validation: pending

Blind v2 has not been written. The rules are frozen (hashes in `backend/tests/fixtures/blind_v2/MANIFEST.json`), and the guidelines and protocol are ready ([blind-v2-protocol.md](blind-v2-protocol.md)). Until an independent author writes it, there is **no** unbiased v4 estimate.

## 4. Warning-sign errors (v4)

**Misses on blind v1 (4)**, all vocabulary:

| Sentence (blind v1) | Sign | Why missed | Status |
|---|---|---|---|
| "…complains his tummy hurts all the time" | abdominal_pain | "tummy hurts" + "all the time" is not a listed persistent form | Not fixed (blind v1 may no longer tune rules) |
| "…he's breathing really fast" | trouble_breathing | Fast breathing is not in the CDC-based list as worded; see PMR-5 | Pending medical rule |
| "Severe pain in my legs, I can barely walk" | severe_muscle_pain | "legs" is not "muscle"; "barely walk" not listed | Not fixed |
| "…the room is spinning" | dizziness | Only persistent forms count ("keeps spinning") | Annotation/clinical boundary, PMR-5 |

**False alarms: 0** on every English set. Over-triggering risk comes mainly from the deliberate rules (uncertain and hypothetical warning signs trigger; family and past ones too, see [medical-safety.md](medical-safety.md) §4).

**Remaining non-warning errors on blind v1 (v4):** see the raw file. They are mostly vocabulary (status-only accuracy 43/50).

## 5. Limitations of this benchmark

- One author wrote all rules and all data, so vocabulary overlap between rules and test sentences is likely.
- Small samples: 15 warning signs on blind v1 English. A 95% interval for 11/15 is roughly 0.48–0.89.
- Sentences are written examples, not real user messages: few typos, no long histories, no multi-turn chats.
- Passing tests and benchmarks is **not** clinical validation.
