# Phase 5.2 — Statistical baseline and threshold research

Synthetic descriptive research only. No predictive accuracy or early-warning capability established.

## Methods and beginner learning guide

All candidate windows (14, 28, 56 calendar days) and multipliers (2, 3) are experimental, reported without tuning. Day D uses exactly D−W through D−1. Current/future values are excluded. Rolling mean and rolling sample SD mean these historical statistics are recomputed as the date moves; they differ from Phase 5.1's current-inclusive seven-day descriptive mean.

Historical mean = sum(x)/W; median = middle historical value (mean of middle two for even W). Sample SD = sqrt(sum((x−mean)^2)/(W−1)). Z = (current−mean)/SD, unavailable if SD=0. Z is not an infection probability. Upper thresholds = mean+2SD and mean+3SD; strict greater-than defines a threshold exceedance. Equality does not. A zero-SD threshold remains the mean, while Z is null. Rate thresholds above 1 are not clipped: they are statistical constructions, not probabilities.

Minimum baseline coverage is 100% of the preceding W days. This conservative research rule avoids silently changing calendar composition by dropping nulls. It sacrifices availability, is not clinically validated, and is not selected to optimize exceedances. Leading short windows are insufficient; windows with unsupported history are incomplete. Complete-feed zero counts remain zero. Partial/missing/unknown coverage and zero-denominator rates remain null. A missing current observation prevents evaluation. No interpolation or missing-as-zero substitution occurs.

Counts and rate definitions remain those of Phase 5.1: current, present, self-reported distinct patients on visit date; rates divide by definitely evaluated distinct patients for that symptom. ILI retains the approved same-encounter tri-state rule. Rates are fractions, patients can overlap symptoms, and daily rate means are unweighted rather than pooled patient rates. source-measures.json retains numerators, denominators and coverage.

## Candidate configuration comparison

Exceedance proportion = exceedances / evaluable days. Null current values or baselines are unavailable, not non-exceedances. Different evaluable denominators limit configuration comparisons.

| Series | Window | Multiplier | Evaluable | Unavailable | Exceedances / evaluable | Proportion | Zero-SD baselines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| symptom.fever.patients | 14 | 2 | 113 | 70 | 9/113 | 7.96% | 0 |
| symptom.fever.patients | 14 | 3 | 113 | 70 | 1/113 | 0.88% | 0 |
| symptom.fever.patients | 28 | 2 | 62 | 121 | 5/62 | 8.06% | 0 |
| symptom.fever.patients | 28 | 3 | 62 | 121 | 1/62 | 1.61% | 0 |
| symptom.fever.patients | 56 | 2 | 16 | 167 | 2/16 | 12.50% | 0 |
| symptom.fever.patients | 56 | 3 | 16 | 167 | 0/16 | 0.00% | 0 |
| symptom.fever.rate | 14 | 2 | 84 | 99 | 5/84 | 5.95% | 0 |
| symptom.fever.rate | 14 | 3 | 84 | 99 | 2/84 | 2.38% | 0 |
| symptom.fever.rate | 28 | 2 | 44 | 139 | 3/44 | 6.82% | 0 |
| symptom.fever.rate | 28 | 3 | 44 | 139 | 0/44 | 0.00% | 0 |
| symptom.fever.rate | 56 | 2 | 16 | 167 | 1/16 | 6.25% | 0 |
| symptom.fever.rate | 56 | 3 | 16 | 167 | 0/16 | 0.00% | 0 |
| symptom.cough.patients | 14 | 2 | 113 | 70 | 8/113 | 7.08% | 0 |
| symptom.cough.patients | 14 | 3 | 113 | 70 | 2/113 | 1.77% | 0 |
| symptom.cough.patients | 28 | 2 | 62 | 121 | 5/62 | 8.06% | 0 |
| symptom.cough.patients | 28 | 3 | 62 | 121 | 1/62 | 1.61% | 0 |
| symptom.cough.patients | 56 | 2 | 16 | 167 | 3/16 | 18.75% | 0 |
| symptom.cough.patients | 56 | 3 | 16 | 167 | 1/16 | 6.25% | 0 |
| symptom.cough.rate | 14 | 2 | 78 | 105 | 4/78 | 5.13% | 0 |
| symptom.cough.rate | 14 | 3 | 78 | 105 | 3/78 | 3.85% | 0 |
| symptom.cough.rate | 28 | 2 | 44 | 139 | 1/44 | 2.27% | 0 |
| symptom.cough.rate | 28 | 3 | 44 | 139 | 1/44 | 2.27% | 0 |
| symptom.cough.rate | 56 | 2 | 16 | 167 | 1/16 | 6.25% | 0 |
| symptom.cough.rate | 56 | 3 | 16 | 167 | 0/16 | 0.00% | 0 |
| symptom.sore_throat.patients | 14 | 2 | 113 | 70 | 9/113 | 7.96% | 0 |
| symptom.sore_throat.patients | 14 | 3 | 113 | 70 | 5/113 | 4.42% | 0 |
| symptom.sore_throat.patients | 28 | 2 | 62 | 121 | 4/62 | 6.45% | 0 |
| symptom.sore_throat.patients | 28 | 3 | 62 | 121 | 1/62 | 1.61% | 0 |
| symptom.sore_throat.patients | 56 | 2 | 16 | 167 | 1/16 | 6.25% | 0 |
| symptom.sore_throat.patients | 56 | 3 | 16 | 167 | 0/16 | 0.00% | 0 |
| symptom.sore_throat.rate | 14 | 2 | 88 | 95 | 6/88 | 6.82% | 0 |
| symptom.sore_throat.rate | 14 | 3 | 88 | 95 | 0/88 | 0.00% | 0 |
| symptom.sore_throat.rate | 28 | 2 | 42 | 141 | 2/42 | 4.76% | 0 |
| symptom.sore_throat.rate | 28 | 3 | 42 | 141 | 1/42 | 2.38% | 0 |
| symptom.sore_throat.rate | 56 | 2 | 14 | 169 | 0/14 | 0.00% | 0 |
| symptom.sore_throat.rate | 56 | 3 | 14 | 169 | 0/14 | 0.00% | 0 |
| symptom.runny_nose.patients | 14 | 2 | 113 | 70 | 9/113 | 7.96% | 0 |
| symptom.runny_nose.patients | 14 | 3 | 113 | 70 | 1/113 | 0.88% | 0 |
| symptom.runny_nose.patients | 28 | 2 | 62 | 121 | 6/62 | 9.68% | 0 |
| symptom.runny_nose.patients | 28 | 3 | 62 | 121 | 3/62 | 4.84% | 0 |
| symptom.runny_nose.patients | 56 | 2 | 16 | 167 | 4/16 | 25.00% | 0 |
| symptom.runny_nose.patients | 56 | 3 | 16 | 167 | 2/16 | 12.50% | 0 |
| symptom.runny_nose.rate | 14 | 2 | 80 | 103 | 7/80 | 8.75% | 0 |
| symptom.runny_nose.rate | 14 | 3 | 80 | 103 | 1/80 | 1.25% | 0 |
| symptom.runny_nose.rate | 28 | 2 | 42 | 141 | 1/42 | 2.38% | 0 |
| symptom.runny_nose.rate | 28 | 3 | 42 | 141 | 0/42 | 0.00% | 0 |
| symptom.runny_nose.rate | 56 | 2 | 14 | 169 | 0/14 | 0.00% | 0 |
| symptom.runny_nose.rate | 56 | 3 | 14 | 169 | 0/14 | 0.00% | 0 |
| symptom.ili.patients | 14 | 2 | 113 | 70 | 10/113 | 8.85% | 29 |
| symptom.ili.patients | 14 | 3 | 113 | 70 | 6/113 | 5.31% | 29 |
| symptom.ili.patients | 28 | 2 | 62 | 121 | 6/62 | 9.68% | 5 |
| symptom.ili.patients | 28 | 3 | 62 | 121 | 3/62 | 4.84% | 5 |
| symptom.ili.patients | 56 | 2 | 16 | 167 | 2/16 | 12.50% | 0 |
| symptom.ili.patients | 56 | 3 | 16 | 167 | 1/16 | 6.25% | 0 |
| symptom.ili.rate | 14 | 2 | 82 | 101 | 6/82 | 7.32% | 20 |
| symptom.ili.rate | 14 | 3 | 82 | 101 | 4/82 | 4.88% | 20 |
| symptom.ili.rate | 28 | 2 | 44 | 139 | 2/44 | 4.55% | 5 |
| symptom.ili.rate | 28 | 3 | 44 | 139 | 2/44 | 4.55% | 5 |
| symptom.ili.rate | 56 | 2 | 16 | 167 | 1/16 | 6.25% | 0 |
| symptom.ili.rate | 56 | 3 | 16 | 167 | 0/16 | 0.00% | 0 |

## Actual calculations

Each example retains the exact historical boundaries, supported n, mean, median, sample SD, Z and thresholds. Full histories are in analysis.json.

symptom.fever.patients: {"date": "2026-06-15", "historical_n": 14, "history_end": "2026-06-14", "history_start": "2026-06-01", "mean": 1.4285714285714286, "median": 1.0, "reason": null, "required_n": 14, "sample_sd": 0.7559289460184545, "thresholds": {"2": {"exceeded": false, "upper": 2.9404293206083376}, "3": {"exceeded": false, "upper": 3.696358266626792}}, "value": 0, "z_score": -1.889822365046136, "z_unavailable_reason": null}

symptom.fever.rate: {"date": "2026-06-30", "historical_n": 14, "history_end": "2026-06-29", "history_start": "2026-06-16", "mean": 0.4166666666666667, "median": 0.3333333333333333, "reason": null, "required_n": 14, "sample_sd": 0.3783680657275309, "thresholds": {"2": {"exceeded": false, "upper": 1.1734027981217285}, "3": {"exceeded": false, "upper": 1.5517708638492593}}, "value": 0.5, "z_score": 0.22024409796080155, "z_unavailable_reason": null}

symptom.cough.patients: {"date": "2026-06-15", "historical_n": 14, "history_end": "2026-06-14", "history_start": "2026-06-01", "mean": 1.1428571428571428, "median": 1.0, "reason": null, "required_n": 14, "sample_sd": 0.6629935441317959, "thresholds": {"2": {"exceeded": false, "upper": 2.468844231120735}, "3": {"exceeded": false, "upper": 3.1318377752525306}}, "value": 0, "z_score": -1.723783214742669, "z_unavailable_reason": null}

symptom.cough.rate: {"date": "2026-08-02", "historical_n": 14, "history_end": "2026-08-01", "history_start": "2026-07-19", "mean": 0.20833333333333331, "median": 0.29166666666666663, "reason": null, "required_n": 14, "sample_sd": 0.19814848097530424, "thresholds": {"2": {"exceeded": false, "upper": 0.6046302952839417}, "3": {"exceeded": false, "upper": 0.802778776259246}}, "value": 0.5, "z_score": 1.4719601443879746, "z_unavailable_reason": null}

symptom.sore_throat.patients: {"date": "2026-06-15", "historical_n": 14, "history_end": "2026-06-14", "history_start": "2026-06-01", "mean": 0.6428571428571429, "median": 0.5, "reason": null, "required_n": 14, "sample_sd": 0.744946343668492, "thresholds": {"2": {"exceeded": false, "upper": 2.132749830194127}, "3": {"exceeded": false, "upper": 2.877696173862619}}, "value": 0, "z_score": -0.8629576456357778, "z_unavailable_reason": null}

symptom.sore_throat.rate: {"date": "2026-06-30", "historical_n": 14, "history_end": "2026-06-29", "history_start": "2026-06-16", "mean": 0.39166666666666666, "median": 0.5, "reason": null, "required_n": 14, "sample_sd": 0.33555350370120385, "thresholds": {"2": {"exceeded": false, "upper": 1.0627736740690743}, "3": {"exceeded": false, "upper": 1.3983271777702782}}, "value": 0.5, "z_score": 0.32284965627955287, "z_unavailable_reason": null}

symptom.runny_nose.patients: {"date": "2026-06-15", "historical_n": 14, "history_end": "2026-06-14", "history_start": "2026-06-01", "mean": 0.6428571428571429, "median": 0.0, "reason": null, "required_n": 14, "sample_sd": 0.8418973861410954, "thresholds": {"2": {"exceeded": false, "upper": 2.3266519151393337}, "3": {"exceeded": false, "upper": 3.168549301280429}}, "value": 0, "z_score": -0.7635813502209936, "z_unavailable_reason": null}

symptom.runny_nose.rate: {"date": "2026-06-30", "historical_n": 14, "history_end": "2026-06-29", "history_start": "2026-06-16", "mean": 0.27976190476190477, "median": 0.25, "reason": null, "required_n": 14, "sample_sd": 0.2459221761609081, "thresholds": {"2": {"exceeded": false, "upper": 0.771606257083721}, "3": {"exceeded": false, "upper": 1.017528433244629}}, "value": 0.0, "z_score": -1.137603404171469, "z_unavailable_reason": null}

symptom.ili.patients: {"date": "2026-06-15", "historical_n": 14, "history_end": "2026-06-14", "history_start": "2026-06-01", "mean": 0.5714285714285714, "median": 0.5, "reason": null, "required_n": 14, "sample_sd": 0.646206172658864, "thresholds": {"2": {"exceeded": false, "upper": 1.8638409167462995}, "3": {"exceeded": false, "upper": 2.5100470894051634}}, "value": 0, "z_score": -0.8842821310068665, "z_unavailable_reason": null}

symptom.ili.rate: {"date": "2026-07-01", "historical_n": 14, "history_end": "2026-06-30", "history_start": "2026-06-17", "mean": 0.023809523809523808, "median": 0.0, "reason": null, "required_n": 14, "sample_sd": 0.0890870806374748, "thresholds": {"2": {"exceeded": false, "upper": 0.2019836850844734}, "3": {"exceeded": false, "upper": 0.29107076572194823}}, "value": 0.0, "z_score": -0.2672612419124244, "z_unavailable_reason": null}

## Suitability, weekday effects and sensitivity

Sparse integer counts are discrete, often zero and non-normal. Gaussian tail probabilities cannot be inferred from these thresholds. Flat low-count ILI windows can have zero SD; small rate denominators cause large jumps. Longer windows lose more leading days and more windows to missing observations. Higher multipliers cannot increase exceedances on a common supported set. No candidate is selected as a winner.

Weekday means, sample sizes and missingness for all ten series are in analysis.json under weekday. Unequal coverage, intentional feed schedules and chance affect these differences. No weekday correction, significance test or unsupported seasonality adjustment is applied.

## Historical availability and laboratory revisions

This analysis uses retrospectively corrected source-snapshot values. Symptom observed_at does not establish ingestion or revision availability; coverage has no verified historical ingestion record. Prior-date exclusion does not establish a leakage-free historical simulation. No such simulation is claimed. Laboratory revisions, delayed availability and retractions remain unchanged and are reconciled by the Phase 5.1 raw-source checker; labs are not baseline inputs. Never substitute latest corrected lab outcomes into a historical target or interpret a symptom exceedance as confirmed infection.

## Figures, reconciliation and reproduction

[Figure gallery](charts.html): all ten series, three windows, upper thresholds, observed-value exceedance markers and visible gaps. Missing baseline lines indicate baseline unavailable even when daily values remain visible. [Candidate comparison](comparison.svg) shows all configurations and exact fractions. [Reconciliation](reconciliation.json) checks all 183 source dates independently, including laboratory revision boundaries. [Source measures](source-measures.json) retain patient denominators and coverage. [Analysis](analysis.json) includes per-day historical n, required n and unavailable reasons.

Run from backend: `../.venv/bin/python -m research.baselines` then `../.venv/bin/python -m research.baselines --check`. The latter compares all regenerated bytes without writing. __main__.py prepares validated research_days/series_catalog data; statistics.py separates baseline/evaluate/summarize; figures.py draws standalone SVGs using the existing renderer; report.py explains results. manifest.json binds input/output hashes. Production does not import this research package.

Practise by manually recomputing the first available 14-day example, then changing today's value in a disposable list: the baseline must stay unchanged. Insert None into yesterday's value: the full-window baseline becomes unavailable. Compare a flat-zero history: thresholds remain zero and Z is unavailable. Never edit the source to improve a research result.

## Limitations and Phase 5.3 recommendation

The six-month synthetic sample has no latent infection trajectory or independent outbreak labels. Repeat patients, overlapping windows, increasing visit volumes, shared generation assumptions and non-random missingness limit interpretation. No sensitivity, specificity, forecasts, individual scores or real-world early-warning evidence are calculated.

Proceed to Phase 5.3 only as a separately approved methods exercise with a predeclared objective and information-cutoff policy. Do not use these data to validate outbreak performance. Such claims require independently governed longitudinal data with ingestion histories, stable denominators and independent ground truth. No threshold is recommended as a clinical default. Phase 5.3 has not started.

See ../phase-5.2-review.md for modified files and executed verification.
