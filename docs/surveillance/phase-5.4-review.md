# Phase 5.4 completion review

Controlled anomaly detection research is complete for review. The original surveillance dataset remains unsuitable for validating forecasting or early-warning capability. This phase scores a separate arithmetic benchmark only. Phase 5.5 has not started.

## Deliverables

- [Research report, full comparison tables and beginner learning guide](phase-5.4/report.md)
- [All held-out benchmark figures](phase-5.4/charts.html)
- [Complete point/event results](phase-5.4/results.json) and [daily algorithm traces](phase-5.4/traces.json)
- [Frozen benchmark manifest](../../backend/research/data/anomaly_benchmark/v1/manifest.json), [observations](../../backend/research/data/anomaly_benchmark/v1/observations.json), [labels](../../backend/research/data/anomaly_benchmark/v1/labels.json) and [parameters](../../backend/research/data/anomaly_benchmark/v1/configurations.json)
- [Research artifact manifest](phase-5.4/manifest.json) and [executed verification](phase-5.4-verification.json)

## Frozen design

A separate command froze benchmark observations, labels, eight parameter configurations and algorithm/generator source hashes before scoring. The evaluator refuses changed frozen inputs. No parameter was tuned against held-out scores. All 60 previous baseline configurations and the full 10,440-record lag analysis were reviewed; none was selected as an optimal setting.

There are 11 scenario templates per split, each 180 consecutive dates, with independent development/evaluation random seeds. The deterministic zero-variance fixture is intentionally identical across splits and is explicitly an edge-condition test, not independent evaluation evidence. Both splits share templates, so generalization beyond these controlled conditions is not established. Observations and labels live in separate files; detectors receive no labels.

The eight configurations are four rolling Z configurations (14/28-day history, thresholds 2/3), two fixed-initial-calibration EWMA configurations (28 days, lambda .2/.4, limit multiplier 3), and two upward standardized CUSUM configurations (28 days, reference .5, thresholds 4/5). This covers 176 scenario/configuration evaluations, including 88 held-out evaluations.

## Findings to inspect without selecting a winner

- Every held-out spike configuration detected the one labelled day with zero delay, but false-positive counts differed. For example, z_w14_h2 had 9 FP and 1 TP, while z_w14_h3 had 0 FP and 1 TP in this single realization. This does not justify choosing the latter as optimal.
- The small persistent-change case was missed by both h=3 Z configurations, while other configurations detected within 5–6 calendar days. Point-level recall and event-level detection are different: one detection is enough for event detection but does not make every anomalous day a true positive.
- An unlabelled encounter-volume change caused 90 false-positive days for each fixed-baseline EWMA configuration. It is a deliberately defined nuisance, not target anomaly truth. Fixed CUSUM had 60–70 FP days; rolling Z adapted and had 2–10. Adaptation, baseline policy and repeated stateful detections are part of this comparison.
- In the zero-variance scenario, fixed-calibration EWMA/CUSUM had all 180 days unavailable. They were not credited with true negatives or assigned a zero detection delay. Rolling Z became evaluable only once preceding history acquired variation, detecting the labelled event after one day; its earliest anomaly day remained unavailable.
- Missing periods reduced support differently: rolling Z loses historical windows around a gap, whereas the documented EWMA/CUSUM reset policy can resume with fixed original calibration. Ratios therefore have different denominators and should not be compared without those support counts.

No synthetic result above is a clinical performance estimate. One seeded realization per stochastic template is insufficient for robust rankings, and the original surveillance dataset was not given invented outbreak labels.

## Modified-file summary

Only the following new paths were added; all pre-existing working-tree changes were preserved.

| New path | Purpose |
| --- | --- |
| backend/research/anomalies/__init__.py | Isolated research package |
| backend/research/anomalies/configuration.py | Eight prespecified configurations |
| backend/research/anomalies/labels.py | Independent event intervals |
| backend/research/anomalies/benchmark.py | Fixed-seed controlled benchmark generation |
| backend/research/anomalies/freeze.py | Pre-scoring freeze and SHA-256 verification |
| backend/research/anomalies/algorithms.py | Z-score, EWMA and upward CUSUM with explicit state/availability rules |
| backend/research/anomalies/evaluation.py | Separate point/event metrics and explicit ratio denominators |
| backend/research/anomalies/visualization.py | Standalone observed/signal/baseline/threshold figures |
| backend/research/anomalies/report.py | Complete comparison, equations, examples and learning guide |
| backend/research/anomalies/__main__.py | CLI orchestration, prior-research review and artifact manifests |
| backend/research/data/anomaly_benchmark/v1/ | Four frozen benchmark/configuration/label/manifest files |
| backend/tests/test_surveillance_anomalies.py | 17 statistical, temporal, missingness, evaluation and reproducibility tests |
| docs/surveillance/phase-5.4/ | 94 reproducible outputs, including 88 SVG figures |
| docs/surveillance/phase-5.4-review.md | Completion review and modified-file summary |
| docs/surveillance/phase-5.4-verification.json | Final executed checks |

## Verification and reproduction

From backend, run ../.venv/bin/python -m research.anomalies --check to reproduce outputs in memory and compare bytes. Frozen input verification happens before scoring. Do not rerun --freeze on an existing benchmark; it refuses overwrite. Tests independently regenerate the benchmark, compare both development/evaluation sets, build outputs twice and verify complete metric accounting.

Known examples verify exact Z, EWMA and CUSUM values; tests also cover strict threshold equality, initialization, post-alarm/gap resets, zero variance, incomplete history, future-value exclusion, label isolation, point metrics, event boundaries, unavailable events and calendar detection delay. Every figure is XML-parsed. The EWMA missing-period figure was visually reviewed in the native browser for truth bands, missing gaps, reset limits and delay annotation.

The full backend and frontend regression results, 817-file preservation check and frozen-v4 hashes are recorded in phase-5.4-verification.json. No frontend production build is claimed because the application was not changed. No dependencies installed, commits or pushes occurred.

## Recommendation

A separately approved Phase 5.5 could investigate frozen replication seeds and nuisance/missingness sensitivity under a prespecified protocol. Do not turn these benchmark results into production alarms, medical predictions or claims of real-world early-warning performance. No configuration is recommended as clinically valid. Stop for review.
