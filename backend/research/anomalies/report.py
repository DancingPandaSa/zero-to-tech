"""English educational report and complete method comparison."""
import json


def report(results, configs):
    text='''# Phase 5.4 — Controlled anomaly detection research

**Algorithm verification and statistical education only. Synthetic benchmark results do not establish forecasting, clinical accuracy or real-world early-warning capability.**

## Prior research and scope

Phases 5.1–5.3 established that the original surveillance data has no independent outbreak ground truth or validated infection trajectory. All 60 baseline configurations and 10,440 lag records were reviewed; none determines a preferred detector here. previous-research-review.json records that review. The original dataset, previous research, production APIs/frontend, frozen extractor and practice files remain unchanged. The optional original-data application is deliberately omitted: only the separate controlled benchmark is scored.

## Independent benchmark and freeze protocol

The new benchmark is backend/research/data/anomaly_benchmark/v1, separate from all existing surveillance sources. It contains 22 scenarios of 180 consecutive dates beginning 2030-01-01: 11 development and 11 held-out evaluation scenarios. These dates are simulation indices, not future real-world forecasts. Fixed base seeds are 540100 (development) and 540900 (evaluation), plus the scenario's fixed ordinal 0–10. Each scenario has its own standard-library Random stream. The deterministic zero-variance fixture has identical values in both splits despite distinct seeds and IDs; it is an edge-condition check, not independent evaluation evidence. Other development/evaluation scenarios use distinct stochastic streams and values. Development/evaluation use different seeds but the same templates; this tests algorithm behavior, not independent epidemiology or broad generalization.

Before any scoring, a separate --freeze invocation wrote observations.json, labels.json, configurations.json and their SHA-256 manifest. Frozen generation, label, configuration and algorithm source hashes are also checked before scoring. Existing frozen files are never overwritten by --freeze. Configurations were prespecified without looking at evaluation scores and are not tuned afterward. Tests independently regenerate the benchmark and compare it to the frozen files. Ground-truth labels are separate from observations and are never passed to a detector.

### Generation rules (zero-based day indices, inclusive intervals)

Default values are independent Gaussian draws with mean 20 and SD 2, in generic continuous signal units rather than patient counts. Unless stated otherwise, encounter volume is 100. All ordinary coverage is complete. The first 28 days precede every event.

| Scenario | Controlled process | Labelled anomaly interval |
| --- | --- | --- |
| Normal | Ordinary random variation | None |
| Spike | Add 12 on day 90 | 90–90 |
| Gradual | Add (day−89)×0.25 on days 90–119 | 90–119 |
| Level shift | Add 5 on days 90–119 | 90–119 |
| Small persistent | Add 1 on days 90–139 | 90–139 |
| Low count | Binomial(20,0.02) background; add 2 on days 90–119 | 90–119 |
| Weekday | Add 6 on Monday–Friday, subtract 6 on weekends | None; nuisance pattern |
| Volume change | Volume rises 100→160 on day 90; multiply background by volume/100 | None; nuisance rather than target anomaly |
| Missing period | Add 5 on 90–119; missing 96–104, unknown 140–142 | 90–119 |
| Partial coverage | Add 5 on 90–119; partial 96–104 | 90–119 |
| Zero variance | Background fixed at 20; add 3 on 90–109 | 90–109 |

Actual start/end calendar dates and event IDs are in labels.json. Missing/unknown rows have no observed value; partial rows retain observed_value separately but complete value stays null. The generator does not publish hidden complete values for missing days. Algorithms use only complete values and preserve calendar rows. Complete zero counts remain valid observations.

Weekday and volume scenarios intentionally have no target labels: detections there are false positives relative to the benchmark's target definition, even though they respond to a real nuisance change. No adjustment for weekday or volume is fitted. Low counts violate approximate normal assumptions; zero variance tests explicit unavailability rather than adding arbitrary epsilon noise.

## Methods and beginner learning guide

### Z-score

At date D, use exactly the preceding W calendar observations, excluding today. Every one must be complete. Mean = sum(x)/W; sample SD = sqrt(sum((x−mean)^2)/(W−1)); Z = (today−mean)/SD. A signal is detected only when Z is strictly greater than h. Equality is not a detection. Window shortage, any unsupported historical value, unsupported current value or zero SD produces a null decision. Unlike Phase 5.2's defined flat-window raw threshold, a Z-score decision itself requires a defined SD; no earlier definition is changed.

### EWMA

Calibrate mean mu and sample SD s once from the first W complete historical dates. All those observations precede the first evaluation. Initialize E0=mu. At a supported evaluation, E=lambda×x+(1−lambda)×previous_E. The upper limit after j consecutive supported updates is mu+L×s×sqrt(lambda/(2−lambda)×[1−(1−lambda)^(2j)]). Detect strict E>limit. This familiar transient limit assumes independent stationary observations and known baseline parameters; estimated parameters, discreteness, nuisance patterns and resets make nominal false-alarm interpretations inappropriate here. No target average run length is claimed.

At a missing/partial/unknown date, output null, reset E to uninitialized and j to zero; the next supported update initializes from the original calibration mu. No interpolation, decay across a gap or hidden zero is used. Detections do not reset EWMA. Initial incomplete or zero-variance calibration leaves the method unavailable; no future recalibration is silently attempted.

### Upward CUSUM

Use the same fixed first-W calibration. Standardize today's residual z=(x−mu)/s. Initialize C0=0 and update C=max(0,previous_C+z−k). Detect strict C>h. k is the standardized reference allowance, h the standardized decision threshold. After detection reset state to zero for the next day, while retaining the pre-reset crossing in the trace. Missing/partial/unknown dates output null and reset state; the next supported date starts at zero with the original calibration. Zero variance or incomplete calibration remains unavailable. These parameters are experimental, not clinical alarms or calibrated average-run-length guarantees.

Fixed initial calibration makes EWMA/CUSUM different from the rolling Z baseline; adaptation and post-event carryover are part of the comparison, not evidence of one method's superiority. All methods see only observations at or before each evaluation date; no event labels or future baseline values enter run().

### Prespecified configurations

'''
    text+='\n'.join('- '+json.dumps(c,sort_keys=True) for c in configs)
    text+='''

### Known calculation examples (illustrative unit tests, not held-out findings)

With initial history [1,2,3], mu=2 and sample SD=1. Today's 4 gives Z=2: threshold h=2 is exactly equal and does not detect. An EWMA with lambda=0.5 starts at 2, then inputs 4,4 produce 3,3.5. At L=3 the first limit is 3.5, so first E=3 does not detect. Upward CUSUM with standardized residuals [1,1,−1], k=0.5 yields states [0.5,1,0] before any decision reset. At h=1 the state equal to 1 does not detect; a third positive residual would yield 1.5, detect, and reset to zero. These sequences verify equations independently of benchmark labels.

## Evaluation contract and denominators

Point-level evaluation uses only dates with a Boolean decision. TP = detected inside a labelled interval, FP = detected outside, FN = nondetected inside, TN = nondetected outside. Unavailable dates, including warm-up and gaps, are counted separately and never become TN or FN. Precision=TP/(TP+FP), recall=TP/(TP+FN), FPR=FP/(FP+TN). Every ratio contains numerator, denominator and null when denominator zero. An unavailable-positive day is not silently treated as an evaluable missed detection.

Event detection window is exactly the inclusive labelled start through end, with no grace period. An event is evaluable if at least one decision in its interval is available. It is detected if any such decision is true; first detection delay is calendar days from labelled start to first detection. No detection yields null delay, not zero or an invented end-of-window penalty. Detections before start or after end do not count for that event. Event detection rate uses evaluable events; all_event_detection_fraction separately uses all labelled events. Entirely unavailable events remain explicit. Scenarios with no events have null event rates. Individual event results retain dates, supported/unavailable days and first detection; no pooling hides unequal support.

## Complete comparison results

All prespecified configurations and both splits follow. Figures show every held-out scenario/configuration. Different availability sets limit comparisons. Event counts below use evaluable events, not clinical outbreak labels.

| Split / scenario | Config | TP | FP | TN | FN | Unavailable | Precision n/d | Recall n/d | FPR n/d | Events n/d | Delays (days) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- |
'''
    for r in results:
        fraction=lambda key:f'{r[key]["numerator"]}/{r[key]["denominator"]}'+(' (N/A)' if r[key]['value'] is None else f' ({100*r[key]["value"]:.1f}%)')
        delays=', '.join('N/A' if e['delay_calendar_days'] is None else str(e['delay_calendar_days']) for e in r['events']) or 'no events'
        text+=f'| {r["scenario_id"]} | {r["configuration"]["id"]} | {r["tp"]} | {r["fp"]} | {r["tn"]} | {r["fn"]} | {r["unavailable_days"]} | {fraction("precision")} | {fraction("recall")} | {fraction("false_positive_rate")} | {fraction("event_detection_rate")} | {delays} |\n'
    text+='''
## Reading the artifacts and practising

[Figure gallery](charts.html) contains 88 held-out scenario/configuration SVGs. Gold shows labelled intervals, gray shows unsupported coverage, blue observations/signals, green historical means, orange decision limits and red detection markers. Each figure shows event delay and unavailable days. Negative Z values remain visible; signal units differ across methods. traces.json exposes baseline means/SDs, pre-reset signals, limits, decisions, reset flags, post-reset state and state age for every date. results.json contains all confusion counts, ratios and event results. The frozen benchmark manifest records seeds, labels and parameters before scoring.

From backend run ../.venv/bin/python -m research.anomalies --check for read-only artifact reproduction. To practise, inspect one fixed scenario in observations.json, trace its first calibration and evaluation by hand, then compare traces.json. Modify only disposable lists in tests to insert a missing observation or change a future value; earlier outputs must not change. labels.py and evaluation.py define truth/accounting separately from algorithms.py. benchmark.py generates only this new benchmark; configuration.py prespecifies parameters; freeze.py verifies immutable inputs; visualization.py/report.py create standalone research artifacts. No production integration is performed.

## Limitations and Phase 5.5 recommendation

Only one seeded realization of each template exists per split. Shared template design, few events, estimated calibration, random variation, non-normal counts, repeated statistical testing, stateful dependence, changing volume and weekday nuisances limit all apparent rankings. Parameter estimates are not oracle population parameters. Detection delay is conditional on detected/evaluable events and should not be read without missed/unavailable events. Warm-up is excluded from accuracy denominators and explicitly counted; this is not full-period availability. The fixed calibration policy can leave the zero-variance method unavailable throughout, while rolling Z may resume after its window contains variation.

Benchmark labels are controlled arithmetic interventions, not disease or transmission ground truth. Synthetic precision/recall are algorithm-verification measurements only and cannot transfer to clinical performance. The original surveillance data still cannot establish forecasting or early-warning capability. No individual risk scores, causal claims or clinical recommendations are made.

Proceed to Phase 5.5 only after separate approval of a prespecified methods question. A useful next methods step could examine independently frozen replications and nuisance/missingness sensitivity with no tuning on held-out runs; production alarms or real-world validation require independent governed clinical evidence, stable denominators and verified availability histories. No preferred configuration is declared. Phase 5.5 has not begun.

See ../phase-5.4-review.md and ../phase-5.4-verification.json for modified files and final executed checks.
'''
    return text
