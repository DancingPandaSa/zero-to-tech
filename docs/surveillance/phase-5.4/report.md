# Phase 5.4 — Controlled anomaly detection research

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

- {"id": "z_w14_h2", "method": "z", "threshold": 2, "window": 14}
- {"id": "z_w14_h3", "method": "z", "threshold": 3, "window": 14}
- {"id": "z_w28_h2", "method": "z", "threshold": 2, "window": 28}
- {"id": "z_w28_h3", "method": "z", "threshold": 3, "window": 28}
- {"id": "ewma_w28_l02", "lambda": 0.2, "method": "ewma", "threshold": 3, "window": 28}
- {"id": "ewma_w28_l04", "lambda": 0.4, "method": "ewma", "threshold": 3, "window": 28}
- {"id": "cusum_w28_k05_h4", "method": "cusum", "reference": 0.5, "threshold": 4, "window": 28}
- {"id": "cusum_w28_k05_h5", "method": "cusum", "reference": 0.5, "threshold": 5, "window": 28}

### Known calculation examples (illustrative unit tests, not held-out findings)

With initial history [1,2,3], mu=2 and sample SD=1. Today's 4 gives Z=2: threshold h=2 is exactly equal and does not detect. An EWMA with lambda=0.5 starts at 2, then inputs 4,4 produce 3,3.5. At L=3 the first limit is 3.5, so first E=3 does not detect. Upward CUSUM with standardized residuals [1,1,−1], k=0.5 yields states [0.5,1,0] before any decision reset. At h=1 the state equal to 1 does not detect; a third positive residual would yield 1.5, detect, and reset to zero. These sequences verify equations independently of benchmark labels.

## Evaluation contract and denominators

Point-level evaluation uses only dates with a Boolean decision. TP = detected inside a labelled interval, FP = detected outside, FN = nondetected inside, TN = nondetected outside. Unavailable dates, including warm-up and gaps, are counted separately and never become TN or FN. Precision=TP/(TP+FP), recall=TP/(TP+FN), FPR=FP/(FP+TN). Every ratio contains numerator, denominator and null when denominator zero. An unavailable-positive day is not silently treated as an evaluable missed detection.

Event detection window is exactly the inclusive labelled start through end, with no grace period. An event is evaluable if at least one decision in its interval is available. It is detected if any such decision is true; first detection delay is calendar days from labelled start to first detection. No detection yields null delay, not zero or an invented end-of-window penalty. Detections before start or after end do not count for that event. Event detection rate uses evaluable events; all_event_detection_fraction separately uses all labelled events. Entirely unavailable events remain explicit. Scenarios with no events have null event rates. Individual event results retain dates, supported/unavailable days and first detection; no pooling hides unequal support.

## Complete comparison results

All prespecified configurations and both splits follow. Figures show every held-out scenario/configuration. Different availability sets limit comparisons. Event counts below use evaluable events, not clinical outbreak labels.

| Split / scenario | Config | TP | FP | TN | FN | Unavailable | Precision n/d | Recall n/d | FPR n/d | Events n/d | Delays (days) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- |
| development-normal | z_w14_h2 | 0 | 7 | 159 | 0 | 14 | 0/7 (0.0%) | 0/0 (N/A) | 7/166 (4.2%) | 0/0 (N/A) | no events |
| development-normal | z_w14_h3 | 0 | 1 | 165 | 0 | 14 | 0/1 (0.0%) | 0/0 (N/A) | 1/166 (0.6%) | 0/0 (N/A) | no events |
| development-normal | z_w28_h2 | 0 | 4 | 148 | 0 | 28 | 0/4 (0.0%) | 0/0 (N/A) | 4/152 (2.6%) | 0/0 (N/A) | no events |
| development-normal | z_w28_h3 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-normal | ewma_w28_l02 | 0 | 2 | 150 | 0 | 28 | 0/2 (0.0%) | 0/0 (N/A) | 2/152 (1.3%) | 0/0 (N/A) | no events |
| development-normal | ewma_w28_l04 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-normal | cusum_w28_k05_h4 | 0 | 2 | 150 | 0 | 28 | 0/2 (0.0%) | 0/0 (N/A) | 2/152 (1.3%) | 0/0 (N/A) | no events |
| development-normal | cusum_w28_k05_h5 | 0 | 1 | 151 | 0 | 28 | 0/1 (0.0%) | 0/0 (N/A) | 1/152 (0.7%) | 0/0 (N/A) | no events |
| development-spike | z_w14_h2 | 1 | 6 | 159 | 0 | 14 | 1/7 (14.3%) | 1/1 (100.0%) | 6/165 (3.6%) | 1/1 (100.0%) | 0 |
| development-spike | z_w14_h3 | 1 | 2 | 163 | 0 | 14 | 1/3 (33.3%) | 1/1 (100.0%) | 2/165 (1.2%) | 1/1 (100.0%) | 0 |
| development-spike | z_w28_h2 | 1 | 2 | 149 | 0 | 28 | 1/3 (33.3%) | 1/1 (100.0%) | 2/151 (1.3%) | 1/1 (100.0%) | 0 |
| development-spike | z_w28_h3 | 1 | 1 | 150 | 0 | 28 | 1/2 (50.0%) | 1/1 (100.0%) | 1/151 (0.7%) | 1/1 (100.0%) | 0 |
| development-spike | ewma_w28_l02 | 1 | 2 | 149 | 0 | 28 | 1/3 (33.3%) | 1/1 (100.0%) | 2/151 (1.3%) | 1/1 (100.0%) | 0 |
| development-spike | ewma_w28_l04 | 1 | 1 | 150 | 0 | 28 | 1/2 (50.0%) | 1/1 (100.0%) | 1/151 (0.7%) | 1/1 (100.0%) | 0 |
| development-spike | cusum_w28_k05_h4 | 1 | 0 | 151 | 0 | 28 | 1/1 (100.0%) | 1/1 (100.0%) | 0/151 (0.0%) | 1/1 (100.0%) | 0 |
| development-spike | cusum_w28_k05_h5 | 1 | 0 | 151 | 0 | 28 | 1/1 (100.0%) | 1/1 (100.0%) | 0/151 (0.0%) | 1/1 (100.0%) | 0 |
| development-gradual | z_w14_h2 | 1 | 5 | 131 | 29 | 14 | 1/6 (16.7%) | 1/30 (3.3%) | 5/136 (3.7%) | 1/1 (100.0%) | 7 |
| development-gradual | z_w14_h3 | 0 | 1 | 135 | 30 | 14 | 0/1 (0.0%) | 0/30 (0.0%) | 1/136 (0.7%) | 0/1 (0.0%) | N/A |
| development-gradual | z_w28_h2 | 3 | 5 | 117 | 27 | 28 | 3/8 (37.5%) | 3/30 (10.0%) | 5/122 (4.1%) | 1/1 (100.0%) | 7 |
| development-gradual | z_w28_h3 | 0 | 1 | 121 | 30 | 28 | 0/1 (0.0%) | 0/30 (0.0%) | 1/122 (0.8%) | 0/1 (0.0%) | N/A |
| development-gradual | ewma_w28_l02 | 24 | 4 | 118 | 6 | 28 | 24/28 (85.7%) | 24/30 (80.0%) | 4/122 (3.3%) | 1/1 (100.0%) | 6 |
| development-gradual | ewma_w28_l04 | 20 | 1 | 121 | 10 | 28 | 20/21 (95.2%) | 20/30 (66.7%) | 1/122 (0.8%) | 1/1 (100.0%) | 6 |
| development-gradual | cusum_w28_k05_h4 | 10 | 0 | 122 | 20 | 28 | 10/10 (100.0%) | 10/30 (33.3%) | 0/122 (0.0%) | 1/1 (100.0%) | 6 |
| development-gradual | cusum_w28_k05_h5 | 7 | 0 | 122 | 23 | 28 | 7/7 (100.0%) | 7/30 (23.3%) | 0/122 (0.0%) | 1/1 (100.0%) | 7 |
| development-level_shift | z_w14_h2 | 1 | 5 | 131 | 29 | 14 | 1/6 (16.7%) | 1/30 (3.3%) | 5/136 (3.7%) | 1/1 (100.0%) | 1 |
| development-level_shift | z_w14_h3 | 1 | 1 | 135 | 29 | 14 | 1/2 (50.0%) | 1/30 (3.3%) | 1/136 (0.7%) | 1/1 (100.0%) | 1 |
| development-level_shift | z_w28_h2 | 2 | 5 | 117 | 28 | 28 | 2/7 (28.6%) | 2/30 (6.7%) | 5/122 (4.1%) | 1/1 (100.0%) | 1 |
| development-level_shift | z_w28_h3 | 0 | 0 | 122 | 30 | 28 | 0/0 (N/A) | 0/30 (0.0%) | 0/122 (0.0%) | 0/1 (0.0%) | N/A |
| development-level_shift | ewma_w28_l02 | 29 | 5 | 117 | 1 | 28 | 29/34 (85.3%) | 29/30 (96.7%) | 5/122 (4.1%) | 1/1 (100.0%) | 1 |
| development-level_shift | ewma_w28_l04 | 29 | 2 | 120 | 1 | 28 | 29/31 (93.5%) | 29/30 (96.7%) | 2/122 (1.6%) | 1/1 (100.0%) | 1 |
| development-level_shift | cusum_w28_k05_h4 | 12 | 2 | 120 | 18 | 28 | 12/14 (85.7%) | 12/30 (40.0%) | 2/122 (1.6%) | 1/1 (100.0%) | 1 |
| development-level_shift | cusum_w28_k05_h5 | 10 | 1 | 121 | 20 | 28 | 10/11 (90.9%) | 10/30 (33.3%) | 1/122 (0.8%) | 1/1 (100.0%) | 1 |
| development-persistent_small | z_w14_h2 | 2 | 5 | 111 | 48 | 14 | 2/7 (28.6%) | 2/50 (4.0%) | 5/116 (4.3%) | 1/1 (100.0%) | 0 |
| development-persistent_small | z_w14_h3 | 0 | 0 | 116 | 50 | 14 | 0/0 (N/A) | 0/50 (0.0%) | 0/116 (0.0%) | 0/1 (0.0%) | N/A |
| development-persistent_small | z_w28_h2 | 2 | 4 | 98 | 48 | 28 | 2/6 (33.3%) | 2/50 (4.0%) | 4/102 (3.9%) | 1/1 (100.0%) | 0 |
| development-persistent_small | z_w28_h3 | 0 | 0 | 102 | 50 | 28 | 0/0 (N/A) | 0/50 (0.0%) | 0/102 (0.0%) | 0/1 (0.0%) | N/A |
| development-persistent_small | ewma_w28_l02 | 4 | 1 | 101 | 46 | 28 | 4/5 (80.0%) | 4/50 (8.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 6 |
| development-persistent_small | ewma_w28_l04 | 2 | 1 | 101 | 48 | 28 | 2/3 (66.7%) | 2/50 (4.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 6 |
| development-persistent_small | cusum_w28_k05_h4 | 3 | 2 | 100 | 47 | 28 | 3/5 (60.0%) | 3/50 (6.0%) | 2/102 (2.0%) | 1/1 (100.0%) | 1 |
| development-persistent_small | cusum_w28_k05_h5 | 2 | 1 | 101 | 48 | 28 | 2/3 (66.7%) | 2/50 (4.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 5 |
| development-low_count | z_w14_h2 | 2 | 7 | 129 | 28 | 14 | 2/9 (22.2%) | 2/30 (6.7%) | 7/136 (5.1%) | 1/1 (100.0%) | 0 |
| development-low_count | z_w14_h3 | 1 | 5 | 131 | 29 | 14 | 1/6 (16.7%) | 1/30 (3.3%) | 5/136 (3.7%) | 1/1 (100.0%) | 1 |
| development-low_count | z_w28_h2 | 3 | 6 | 116 | 27 | 28 | 3/9 (33.3%) | 3/30 (10.0%) | 6/122 (4.9%) | 1/1 (100.0%) | 0 |
| development-low_count | z_w28_h3 | 1 | 3 | 119 | 29 | 28 | 1/4 (25.0%) | 1/30 (3.3%) | 3/122 (2.5%) | 1/1 (100.0%) | 1 |
| development-low_count | ewma_w28_l02 | 29 | 9 | 113 | 1 | 28 | 29/38 (76.3%) | 29/30 (96.7%) | 9/122 (7.4%) | 1/1 (100.0%) | 1 |
| development-low_count | ewma_w28_l04 | 29 | 5 | 117 | 1 | 28 | 29/34 (85.3%) | 29/30 (96.7%) | 5/122 (4.1%) | 1/1 (100.0%) | 1 |
| development-low_count | cusum_w28_k05_h4 | 17 | 3 | 119 | 13 | 28 | 17/20 (85.0%) | 17/30 (56.7%) | 3/122 (2.5%) | 1/1 (100.0%) | 1 |
| development-low_count | cusum_w28_k05_h5 | 11 | 1 | 121 | 19 | 28 | 11/12 (91.7%) | 11/30 (36.7%) | 1/122 (0.8%) | 1/1 (100.0%) | 1 |
| development-weekday | z_w14_h2 | 0 | 0 | 166 | 0 | 14 | 0/0 (N/A) | 0/0 (N/A) | 0/166 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | z_w14_h3 | 0 | 0 | 166 | 0 | 14 | 0/0 (N/A) | 0/0 (N/A) | 0/166 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | z_w28_h2 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | z_w28_h3 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | ewma_w28_l02 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | ewma_w28_l04 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | cusum_w28_k05_h4 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-weekday | cusum_w28_k05_h5 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| development-volume_change | z_w14_h2 | 0 | 10 | 156 | 0 | 14 | 0/10 (0.0%) | 0/0 (N/A) | 10/166 (6.0%) | 0/0 (N/A) | no events |
| development-volume_change | z_w14_h3 | 0 | 2 | 164 | 0 | 14 | 0/2 (0.0%) | 0/0 (N/A) | 2/166 (1.2%) | 0/0 (N/A) | no events |
| development-volume_change | z_w28_h2 | 0 | 14 | 138 | 0 | 28 | 0/14 (0.0%) | 0/0 (N/A) | 14/152 (9.2%) | 0/0 (N/A) | no events |
| development-volume_change | z_w28_h3 | 0 | 2 | 150 | 0 | 28 | 0/2 (0.0%) | 0/0 (N/A) | 2/152 (1.3%) | 0/0 (N/A) | no events |
| development-volume_change | ewma_w28_l02 | 0 | 90 | 62 | 0 | 28 | 0/90 (0.0%) | 0/0 (N/A) | 90/152 (59.2%) | 0/0 (N/A) | no events |
| development-volume_change | ewma_w28_l04 | 0 | 90 | 62 | 0 | 28 | 0/90 (0.0%) | 0/0 (N/A) | 90/152 (59.2%) | 0/0 (N/A) | no events |
| development-volume_change | cusum_w28_k05_h4 | 0 | 77 | 75 | 0 | 28 | 0/77 (0.0%) | 0/0 (N/A) | 77/152 (50.7%) | 0/0 (N/A) | no events |
| development-volume_change | cusum_w28_k05_h5 | 0 | 69 | 83 | 0 | 28 | 0/69 (0.0%) | 0/0 (N/A) | 69/152 (45.4%) | 0/0 (N/A) | no events |
| development-missing_period | z_w14_h2 | 3 | 2 | 117 | 4 | 54 | 3/5 (60.0%) | 3/7 (42.9%) | 2/119 (1.7%) | 1/1 (100.0%) | 0 |
| development-missing_period | z_w14_h3 | 1 | 1 | 118 | 6 | 54 | 1/2 (50.0%) | 1/7 (14.3%) | 1/119 (0.8%) | 1/1 (100.0%) | 2 |
| development-missing_period | z_w28_h2 | 2 | 4 | 74 | 4 | 96 | 2/6 (33.3%) | 2/6 (33.3%) | 4/78 (5.1%) | 1/1 (100.0%) | 2 |
| development-missing_period | z_w28_h3 | 1 | 0 | 78 | 5 | 96 | 1/1 (100.0%) | 1/6 (16.7%) | 0/78 (0.0%) | 1/1 (100.0%) | 2 |
| development-missing_period | ewma_w28_l02 | 19 | 10 | 109 | 2 | 40 | 19/29 (65.5%) | 19/21 (90.5%) | 10/119 (8.4%) | 1/1 (100.0%) | 1 |
| development-missing_period | ewma_w28_l04 | 19 | 3 | 116 | 2 | 40 | 19/22 (86.4%) | 19/21 (90.5%) | 3/119 (2.5%) | 1/1 (100.0%) | 1 |
| development-missing_period | cusum_w28_k05_h4 | 10 | 3 | 116 | 11 | 40 | 10/13 (76.9%) | 10/21 (47.6%) | 3/119 (2.5%) | 1/1 (100.0%) | 1 |
| development-missing_period | cusum_w28_k05_h5 | 8 | 1 | 118 | 13 | 40 | 8/9 (88.9%) | 8/21 (38.1%) | 1/119 (0.8%) | 1/1 (100.0%) | 2 |
| development-partial_coverage | z_w14_h2 | 1 | 6 | 130 | 6 | 37 | 1/7 (14.3%) | 1/7 (14.3%) | 6/136 (4.4%) | 1/1 (100.0%) | 0 |
| development-partial_coverage | z_w14_h3 | 1 | 0 | 136 | 6 | 37 | 1/1 (100.0%) | 1/7 (14.3%) | 0/136 (0.0%) | 1/1 (100.0%) | 0 |
| development-partial_coverage | z_w28_h2 | 3 | 1 | 108 | 3 | 65 | 3/4 (75.0%) | 3/6 (50.0%) | 1/109 (0.9%) | 1/1 (100.0%) | 0 |
| development-partial_coverage | z_w28_h3 | 1 | 0 | 109 | 5 | 65 | 1/1 (100.0%) | 1/6 (16.7%) | 0/109 (0.0%) | 1/1 (100.0%) | 0 |
| development-partial_coverage | ewma_w28_l02 | 20 | 5 | 117 | 1 | 37 | 20/25 (80.0%) | 20/21 (95.2%) | 5/122 (4.1%) | 1/1 (100.0%) | 1 |
| development-partial_coverage | ewma_w28_l04 | 18 | 1 | 121 | 3 | 37 | 18/19 (94.7%) | 18/21 (85.7%) | 1/122 (0.8%) | 1/1 (100.0%) | 0 |
| development-partial_coverage | cusum_w28_k05_h4 | 7 | 1 | 121 | 14 | 37 | 7/8 (87.5%) | 7/21 (33.3%) | 1/122 (0.8%) | 1/1 (100.0%) | 1 |
| development-partial_coverage | cusum_w28_k05_h5 | 6 | 1 | 121 | 15 | 37 | 6/7 (85.7%) | 6/21 (28.6%) | 1/122 (0.8%) | 1/1 (100.0%) | 1 |
| development-zero_variance | z_w14_h2 | 2 | 0 | 13 | 11 | 154 | 2/2 (100.0%) | 2/13 (15.4%) | 0/13 (0.0%) | 1/1 (100.0%) | 1 |
| development-zero_variance | z_w14_h3 | 1 | 0 | 13 | 12 | 154 | 1/1 (100.0%) | 1/13 (7.7%) | 0/13 (0.0%) | 1/1 (100.0%) | 1 |
| development-zero_variance | z_w28_h2 | 5 | 0 | 28 | 14 | 133 | 5/5 (100.0%) | 5/19 (26.3%) | 0/28 (0.0%) | 1/1 (100.0%) | 1 |
| development-zero_variance | z_w28_h3 | 2 | 0 | 28 | 17 | 133 | 2/2 (100.0%) | 2/19 (10.5%) | 0/28 (0.0%) | 1/1 (100.0%) | 1 |
| development-zero_variance | ewma_w28_l02 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| development-zero_variance | ewma_w28_l04 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| development-zero_variance | cusum_w28_k05_h4 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| development-zero_variance | cusum_w28_k05_h5 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| evaluation-normal | z_w14_h2 | 0 | 8 | 158 | 0 | 14 | 0/8 (0.0%) | 0/0 (N/A) | 8/166 (4.8%) | 0/0 (N/A) | no events |
| evaluation-normal | z_w14_h3 | 0 | 1 | 165 | 0 | 14 | 0/1 (0.0%) | 0/0 (N/A) | 1/166 (0.6%) | 0/0 (N/A) | no events |
| evaluation-normal | z_w28_h2 | 0 | 6 | 146 | 0 | 28 | 0/6 (0.0%) | 0/0 (N/A) | 6/152 (3.9%) | 0/0 (N/A) | no events |
| evaluation-normal | z_w28_h3 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-normal | ewma_w28_l02 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-normal | ewma_w28_l04 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-normal | cusum_w28_k05_h4 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-normal | cusum_w28_k05_h5 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-spike | z_w14_h2 | 1 | 9 | 156 | 0 | 14 | 1/10 (10.0%) | 1/1 (100.0%) | 9/165 (5.5%) | 1/1 (100.0%) | 0 |
| evaluation-spike | z_w14_h3 | 1 | 0 | 165 | 0 | 14 | 1/1 (100.0%) | 1/1 (100.0%) | 0/165 (0.0%) | 1/1 (100.0%) | 0 |
| evaluation-spike | z_w28_h2 | 1 | 5 | 146 | 0 | 28 | 1/6 (16.7%) | 1/1 (100.0%) | 5/151 (3.3%) | 1/1 (100.0%) | 0 |
| evaluation-spike | z_w28_h3 | 1 | 0 | 151 | 0 | 28 | 1/1 (100.0%) | 1/1 (100.0%) | 0/151 (0.0%) | 1/1 (100.0%) | 0 |
| evaluation-spike | ewma_w28_l02 | 1 | 10 | 141 | 0 | 28 | 1/11 (9.1%) | 1/1 (100.0%) | 10/151 (6.6%) | 1/1 (100.0%) | 0 |
| evaluation-spike | ewma_w28_l04 | 1 | 3 | 148 | 0 | 28 | 1/4 (25.0%) | 1/1 (100.0%) | 3/151 (2.0%) | 1/1 (100.0%) | 0 |
| evaluation-spike | cusum_w28_k05_h4 | 1 | 4 | 147 | 0 | 28 | 1/5 (20.0%) | 1/1 (100.0%) | 4/151 (2.6%) | 1/1 (100.0%) | 0 |
| evaluation-spike | cusum_w28_k05_h5 | 1 | 3 | 148 | 0 | 28 | 1/4 (25.0%) | 1/1 (100.0%) | 3/151 (2.0%) | 1/1 (100.0%) | 0 |
| evaluation-gradual | z_w14_h2 | 2 | 5 | 131 | 28 | 14 | 2/7 (28.6%) | 2/30 (6.7%) | 5/136 (3.7%) | 1/1 (100.0%) | 15 |
| evaluation-gradual | z_w14_h3 | 0 | 1 | 135 | 30 | 14 | 0/1 (0.0%) | 0/30 (0.0%) | 1/136 (0.7%) | 0/1 (0.0%) | N/A |
| evaluation-gradual | z_w28_h2 | 4 | 3 | 119 | 26 | 28 | 4/7 (57.1%) | 4/30 (13.3%) | 3/122 (2.5%) | 1/1 (100.0%) | 15 |
| evaluation-gradual | z_w28_h3 | 0 | 0 | 122 | 30 | 28 | 0/0 (N/A) | 0/30 (0.0%) | 0/122 (0.0%) | 0/1 (0.0%) | N/A |
| evaluation-gradual | ewma_w28_l02 | 13 | 4 | 118 | 17 | 28 | 13/17 (76.5%) | 13/30 (43.3%) | 4/122 (3.3%) | 1/1 (100.0%) | 17 |
| evaluation-gradual | ewma_w28_l04 | 12 | 1 | 121 | 18 | 28 | 12/13 (92.3%) | 12/30 (40.0%) | 1/122 (0.8%) | 1/1 (100.0%) | 17 |
| evaluation-gradual | cusum_w28_k05_h4 | 6 | 0 | 122 | 24 | 28 | 6/6 (100.0%) | 6/30 (20.0%) | 0/122 (0.0%) | 1/1 (100.0%) | 16 |
| evaluation-gradual | cusum_w28_k05_h5 | 4 | 0 | 122 | 26 | 28 | 4/4 (100.0%) | 4/30 (13.3%) | 0/122 (0.0%) | 1/1 (100.0%) | 17 |
| evaluation-level_shift | z_w14_h2 | 2 | 4 | 132 | 28 | 14 | 2/6 (33.3%) | 2/30 (6.7%) | 4/136 (2.9%) | 1/1 (100.0%) | 0 |
| evaluation-level_shift | z_w14_h3 | 1 | 0 | 136 | 29 | 14 | 1/1 (100.0%) | 1/30 (3.3%) | 0/136 (0.0%) | 1/1 (100.0%) | 0 |
| evaluation-level_shift | z_w28_h2 | 5 | 3 | 119 | 25 | 28 | 5/8 (62.5%) | 5/30 (16.7%) | 3/122 (2.5%) | 1/1 (100.0%) | 0 |
| evaluation-level_shift | z_w28_h3 | 1 | 1 | 121 | 29 | 28 | 1/2 (50.0%) | 1/30 (3.3%) | 1/122 (0.8%) | 1/1 (100.0%) | 0 |
| evaluation-level_shift | ewma_w28_l02 | 27 | 5 | 117 | 3 | 28 | 27/32 (84.4%) | 27/30 (90.0%) | 5/122 (4.1%) | 1/1 (100.0%) | 3 |
| evaluation-level_shift | ewma_w28_l04 | 29 | 3 | 119 | 1 | 28 | 29/32 (90.6%) | 29/30 (96.7%) | 3/122 (2.5%) | 1/1 (100.0%) | 1 |
| evaluation-level_shift | cusum_w28_k05_h4 | 13 | 1 | 121 | 17 | 28 | 13/14 (92.9%) | 13/30 (43.3%) | 1/122 (0.8%) | 1/1 (100.0%) | 1 |
| evaluation-level_shift | cusum_w28_k05_h5 | 11 | 0 | 122 | 19 | 28 | 11/11 (100.0%) | 11/30 (36.7%) | 0/122 (0.0%) | 1/1 (100.0%) | 2 |
| evaluation-persistent_small | z_w14_h2 | 2 | 5 | 111 | 48 | 14 | 2/7 (28.6%) | 2/50 (4.0%) | 5/116 (4.3%) | 1/1 (100.0%) | 5 |
| evaluation-persistent_small | z_w14_h3 | 0 | 0 | 116 | 50 | 14 | 0/0 (N/A) | 0/50 (0.0%) | 0/116 (0.0%) | 0/1 (0.0%) | N/A |
| evaluation-persistent_small | z_w28_h2 | 2 | 3 | 99 | 48 | 28 | 2/5 (40.0%) | 2/50 (4.0%) | 3/102 (2.9%) | 1/1 (100.0%) | 5 |
| evaluation-persistent_small | z_w28_h3 | 0 | 0 | 102 | 50 | 28 | 0/0 (N/A) | 0/50 (0.0%) | 0/102 (0.0%) | 0/1 (0.0%) | N/A |
| evaluation-persistent_small | ewma_w28_l02 | 6 | 1 | 101 | 44 | 28 | 6/7 (85.7%) | 6/50 (12.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 5 |
| evaluation-persistent_small | ewma_w28_l04 | 2 | 1 | 101 | 48 | 28 | 2/3 (66.7%) | 2/50 (4.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 5 |
| evaluation-persistent_small | cusum_w28_k05_h4 | 3 | 1 | 101 | 47 | 28 | 3/4 (75.0%) | 3/50 (6.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 5 |
| evaluation-persistent_small | cusum_w28_k05_h5 | 2 | 1 | 101 | 48 | 28 | 2/3 (66.7%) | 2/50 (4.0%) | 1/102 (1.0%) | 1/1 (100.0%) | 6 |
| evaluation-low_count | z_w14_h2 | 4 | 6 | 130 | 26 | 14 | 4/10 (40.0%) | 4/30 (13.3%) | 6/136 (4.4%) | 1/1 (100.0%) | 0 |
| evaluation-low_count | z_w14_h3 | 3 | 3 | 133 | 27 | 14 | 3/6 (50.0%) | 3/30 (10.0%) | 3/136 (2.2%) | 1/1 (100.0%) | 0 |
| evaluation-low_count | z_w28_h2 | 6 | 6 | 116 | 24 | 28 | 6/12 (50.0%) | 6/30 (20.0%) | 6/122 (4.9%) | 1/1 (100.0%) | 0 |
| evaluation-low_count | z_w28_h3 | 2 | 3 | 119 | 28 | 28 | 2/5 (40.0%) | 2/30 (6.7%) | 3/122 (2.5%) | 1/1 (100.0%) | 0 |
| evaluation-low_count | ewma_w28_l02 | 29 | 8 | 114 | 1 | 28 | 29/37 (78.4%) | 29/30 (96.7%) | 8/122 (6.6%) | 1/1 (100.0%) | 1 |
| evaluation-low_count | ewma_w28_l04 | 29 | 4 | 118 | 1 | 28 | 29/33 (87.9%) | 29/30 (96.7%) | 4/122 (3.3%) | 1/1 (100.0%) | 1 |
| evaluation-low_count | cusum_w28_k05_h4 | 18 | 3 | 119 | 12 | 28 | 18/21 (85.7%) | 18/30 (60.0%) | 3/122 (2.5%) | 1/1 (100.0%) | 1 |
| evaluation-low_count | cusum_w28_k05_h5 | 15 | 1 | 121 | 15 | 28 | 15/16 (93.8%) | 15/30 (50.0%) | 1/122 (0.8%) | 1/1 (100.0%) | 1 |
| evaluation-weekday | z_w14_h2 | 0 | 0 | 166 | 0 | 14 | 0/0 (N/A) | 0/0 (N/A) | 0/166 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | z_w14_h3 | 0 | 0 | 166 | 0 | 14 | 0/0 (N/A) | 0/0 (N/A) | 0/166 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | z_w28_h2 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | z_w28_h3 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | ewma_w28_l02 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | ewma_w28_l04 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | cusum_w28_k05_h4 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-weekday | cusum_w28_k05_h5 | 0 | 0 | 152 | 0 | 28 | 0/0 (N/A) | 0/0 (N/A) | 0/152 (0.0%) | 0/0 (N/A) | no events |
| evaluation-volume_change | z_w14_h2 | 0 | 9 | 157 | 0 | 14 | 0/9 (0.0%) | 0/0 (N/A) | 9/166 (5.4%) | 0/0 (N/A) | no events |
| evaluation-volume_change | z_w14_h3 | 0 | 2 | 164 | 0 | 14 | 0/2 (0.0%) | 0/0 (N/A) | 2/166 (1.2%) | 0/0 (N/A) | no events |
| evaluation-volume_change | z_w28_h2 | 0 | 10 | 142 | 0 | 28 | 0/10 (0.0%) | 0/0 (N/A) | 10/152 (6.6%) | 0/0 (N/A) | no events |
| evaluation-volume_change | z_w28_h3 | 0 | 3 | 149 | 0 | 28 | 0/3 (0.0%) | 0/0 (N/A) | 3/152 (2.0%) | 0/0 (N/A) | no events |
| evaluation-volume_change | ewma_w28_l02 | 0 | 90 | 62 | 0 | 28 | 0/90 (0.0%) | 0/0 (N/A) | 90/152 (59.2%) | 0/0 (N/A) | no events |
| evaluation-volume_change | ewma_w28_l04 | 0 | 90 | 62 | 0 | 28 | 0/90 (0.0%) | 0/0 (N/A) | 90/152 (59.2%) | 0/0 (N/A) | no events |
| evaluation-volume_change | cusum_w28_k05_h4 | 0 | 70 | 82 | 0 | 28 | 0/70 (0.0%) | 0/0 (N/A) | 70/152 (46.1%) | 0/0 (N/A) | no events |
| evaluation-volume_change | cusum_w28_k05_h5 | 0 | 60 | 92 | 0 | 28 | 0/60 (0.0%) | 0/0 (N/A) | 60/152 (39.5%) | 0/0 (N/A) | no events |
| evaluation-missing_period | z_w14_h2 | 1 | 5 | 114 | 6 | 54 | 1/6 (16.7%) | 1/7 (14.3%) | 5/119 (4.2%) | 1/1 (100.0%) | 1 |
| evaluation-missing_period | z_w14_h3 | 1 | 0 | 119 | 6 | 54 | 1/1 (100.0%) | 1/7 (14.3%) | 0/119 (0.0%) | 1/1 (100.0%) | 1 |
| evaluation-missing_period | z_w28_h2 | 1 | 3 | 75 | 5 | 96 | 1/4 (25.0%) | 1/6 (16.7%) | 3/78 (3.8%) | 1/1 (100.0%) | 1 |
| evaluation-missing_period | z_w28_h3 | 1 | 0 | 78 | 5 | 96 | 1/1 (100.0%) | 1/6 (16.7%) | 0/78 (0.0%) | 1/1 (100.0%) | 1 |
| evaluation-missing_period | ewma_w28_l02 | 19 | 3 | 116 | 2 | 40 | 19/22 (86.4%) | 19/21 (90.5%) | 3/119 (2.5%) | 1/1 (100.0%) | 2 |
| evaluation-missing_period | ewma_w28_l04 | 19 | 1 | 118 | 2 | 40 | 19/20 (95.0%) | 19/21 (90.5%) | 1/119 (0.8%) | 1/1 (100.0%) | 2 |
| evaluation-missing_period | cusum_w28_k05_h4 | 7 | 0 | 119 | 14 | 40 | 7/7 (100.0%) | 7/21 (33.3%) | 0/119 (0.0%) | 1/1 (100.0%) | 2 |
| evaluation-missing_period | cusum_w28_k05_h5 | 5 | 0 | 119 | 16 | 40 | 5/5 (100.0%) | 5/21 (23.8%) | 0/119 (0.0%) | 1/1 (100.0%) | 3 |
| evaluation-partial_coverage | z_w14_h2 | 3 | 5 | 131 | 4 | 37 | 3/8 (37.5%) | 3/7 (42.9%) | 5/136 (3.7%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | z_w14_h3 | 1 | 1 | 135 | 6 | 37 | 1/2 (50.0%) | 1/7 (14.3%) | 1/136 (0.7%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | z_w28_h2 | 3 | 4 | 105 | 3 | 65 | 3/7 (42.9%) | 3/6 (50.0%) | 4/109 (3.7%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | z_w28_h3 | 1 | 1 | 108 | 5 | 65 | 1/2 (50.0%) | 1/6 (16.7%) | 1/109 (0.9%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | ewma_w28_l02 | 20 | 5 | 117 | 1 | 37 | 20/25 (80.0%) | 20/21 (95.2%) | 5/122 (4.1%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | ewma_w28_l04 | 18 | 1 | 121 | 3 | 37 | 18/19 (94.7%) | 18/21 (85.7%) | 1/122 (0.8%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | cusum_w28_k05_h4 | 9 | 1 | 121 | 12 | 37 | 9/10 (90.0%) | 9/21 (42.9%) | 1/122 (0.8%) | 1/1 (100.0%) | 0 |
| evaluation-partial_coverage | cusum_w28_k05_h5 | 8 | 0 | 122 | 13 | 37 | 8/8 (100.0%) | 8/21 (38.1%) | 0/122 (0.0%) | 1/1 (100.0%) | 0 |
| evaluation-zero_variance | z_w14_h2 | 2 | 0 | 13 | 11 | 154 | 2/2 (100.0%) | 2/13 (15.4%) | 0/13 (0.0%) | 1/1 (100.0%) | 1 |
| evaluation-zero_variance | z_w14_h3 | 1 | 0 | 13 | 12 | 154 | 1/1 (100.0%) | 1/13 (7.7%) | 0/13 (0.0%) | 1/1 (100.0%) | 1 |
| evaluation-zero_variance | z_w28_h2 | 5 | 0 | 28 | 14 | 133 | 5/5 (100.0%) | 5/19 (26.3%) | 0/28 (0.0%) | 1/1 (100.0%) | 1 |
| evaluation-zero_variance | z_w28_h3 | 2 | 0 | 28 | 17 | 133 | 2/2 (100.0%) | 2/19 (10.5%) | 0/28 (0.0%) | 1/1 (100.0%) | 1 |
| evaluation-zero_variance | ewma_w28_l02 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| evaluation-zero_variance | ewma_w28_l04 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| evaluation-zero_variance | cusum_w28_k05_h4 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |
| evaluation-zero_variance | cusum_w28_k05_h5 | 0 | 0 | 0 | 0 | 180 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | N/A |

## Reading the artifacts and practising

[Figure gallery](charts.html) contains 88 held-out scenario/configuration SVGs. Gold shows labelled intervals, gray shows unsupported coverage, blue observations/signals, green historical means, orange decision limits and red detection markers. Each figure shows event delay and unavailable days. Negative Z values remain visible; signal units differ across methods. traces.json exposes baseline means/SDs, pre-reset signals, limits, decisions, reset flags, post-reset state and state age for every date. results.json contains all confusion counts, ratios and event results. The frozen benchmark manifest records seeds, labels and parameters before scoring.

From backend run ../.venv/bin/python -m research.anomalies --check for read-only artifact reproduction. To practise, inspect one fixed scenario in observations.json, trace its first calibration and evaluation by hand, then compare traces.json. Modify only disposable lists in tests to insert a missing observation or change a future value; earlier outputs must not change. labels.py and evaluation.py define truth/accounting separately from algorithms.py. benchmark.py generates only this new benchmark; configuration.py prespecifies parameters; freeze.py verifies immutable inputs; visualization.py/report.py create standalone research artifacts. No production integration is performed.

## Limitations and Phase 5.5 recommendation

Only one seeded realization of each template exists per split. Shared template design, few events, estimated calibration, random variation, non-normal counts, repeated statistical testing, stateful dependence, changing volume and weekday nuisances limit all apparent rankings. Parameter estimates are not oracle population parameters. Detection delay is conditional on detected/evaluable events and should not be read without missed/unavailable events. Warm-up is excluded from accuracy denominators and explicitly counted; this is not full-period availability. The fixed calibration policy can leave the zero-variance method unavailable throughout, while rolling Z may resume after its window contains variation.

Benchmark labels are controlled arithmetic interventions, not disease or transmission ground truth. Synthetic precision/recall are algorithm-verification measurements only and cannot transfer to clinical performance. The original surveillance data still cannot establish forecasting or early-warning capability. No individual risk scores, causal claims or clinical recommendations are made.

Proceed to Phase 5.5 only after separate approval of a prespecified methods question. A useful next methods step could examine independently frozen replications and nuisance/missingness sensitivity with no tuning on held-out runs; production alarms or real-world validation require independent governed clinical evidence, stable denominators and verified availability histories. No preferred configuration is declared. Phase 5.5 has not begun.

See ../phase-5.4-review.md and ../phase-5.4-verification.json for modified files and final executed checks.
