"""English statistical learning guide and descriptive results."""
def report(results, delays):
    text = '''# Phase 5.3 — Lead-lag and cross-correlation research

**Synthetic retrospective research only. No early-warning, causation or forecasting capability established.**

## Review and declared design

Phase 5.1 established sparse generated observations, independent feed outages and no latent infection trajectory. Phase 5.2 retained 60 experimental threshold configurations. All 60 are copied unchanged in value to phase-5.2-configurations.json; none selects dates, signals or lags here.

Five symptom count/rate signals are compared with three pathogens' positive-patient counts, definitive test volumes and positivity: 90 collection-date pairs. Every lag −14 through +14 is evaluated for raw daily values, strict trailing seven-day averages and adjacent-day first differences. Both Pearson and Spearman are reported. Minimum support is 30 valid calendar-aligned pairs, declared as a pragmatic descriptive floor, not proof of independence or power. Constant paired series and insufficient pairs return null with reasons. No best lag, p-values or significance tests are selected.

## Dates, numerators and denominators

Symptoms use visit date in Asia/Taipei. Counts are distinct patients with current, present, self evidence. Rates divide by distinct patients definitely evaluated present or absent for that symptom. ILI retains the approved same-encounter tri-state definition. Patients overlap symptoms. Counts summed across days are patient-days, not period-unique patients.

Laboratory collection series use the latest revision visible at the fixed December 6 snapshot, grouped by specimen collection date. Positive patients are distinct per target/day. Definitive volumes count logical positive-or-negative finalized/corrected target-result items. Positivity = positive definitive items / positive-or-negative items. Indeterminate, pending and cancelled records do not enter that denominator. Repeated specimens can contribute multiple test items while patient counts deduplicate.

Complete-feed true zeros remain zero. Partial, missing or unknown coverage and zero rate denominators remain null. No date compression or interpolation occurs. source-measures.json retains all dates, original coverage, numerators and denominators.

Availability evidence is separate: first-finalized positive target-result items grouped by first-finalized available_at, at most one first notification per logical result. This is observed message evidence, not complete patient totals or new infections. Indeterminate first results do not count positive. Later corrections retain their own histories and never overwrite a first notification. Observed zero means no visible qualifying messages. Complete availability-date totals stay null on every date because no report-date feed coverage is established. These comparisons are explicitly labelled observed_notifications_only; their correlations cannot be interpreted as complete daily activity correlations.

Encounter, symptom onset, collection, result and availability dates remain distinct. The collection curve is retrospectively corrected, whereas notification evidence preserves first messages. Symptom observed_at lacks verified ingestion/revision history, so this is not a leakage-free historical simulation.

## Beginner learning guide

1. Calendar alignment: corr at k pairs symptom x(t) with lab y(t+k). Positive k means symptoms precede lab observations; negative means labs precede symptoms. Out-of-range or missing dates contribute no pair. Date arithmetic, not next-row indexing, preserves gaps.
2. Pearson: center each variable on the means of its valid paired sample; divide summed deviation products by sqrt(sum squared x deviations times sum squared y deviations). It measures linear association, not disease probability. A constant paired variable makes it undefined.
3. Spearman: rank each variable within the same valid pairs, assigning average ranks to exact ties, then calculate Pearson on ranks. This describes monotonic association. Ranks are recalculated for each lag's supported pairs.
4. Cross-correlation: repeat across every declared lag, retaining n for each. Different lags have different denominators; selecting the largest result from many searches creates selection bias. No preferred lag is recommended.
5. Smoothing: t uses t−6 through t only when all seven calendar values exist. It is trailing, never centered. Rate averages are unweighted daily averages, not pooled positivity. Overlapping windows introduce dependence and can broaden or shift apparent lag patterns.
6. First differences: x(t)−x(t−1) requires both adjacent calendar values. This experimental shared-trend sensitivity can amplify noise and does not remove all trends, seasonality or confounding. It is not a fitted clinical model.
7. Autocorrelation: autocorrelation.json compares each series with itself at lags 1 and 7 for every mode, retaining n and both methods. Serial dependence means ordinary independent-observation significance tests are inappropriate.
8. Weekdays: prepared-series.json retains supported weekday means, sample sizes and missingness from Phase 5.1. No unsupported weekday adjustment is applied.

## Descriptive results

'''
    for mode in ('raw','trailing7','difference1'):
        rows=[r for r in results if r['mode']==mode and r['evidence']=='complete_feed_source_snapshot']
        ns=[r['n_pairs'] for r in rows]
        text+=f'- {mode}: {len(rows)} lag records; paired n range {min(ns)}–{max(ns)}; {sum(r["reason"] is not None for r in rows)} unavailable.\n'
    text+='\n### Predeclared zero-lag examples, not selected maxima\n\n| Pair | Mode | n | Pearson | Spearman |\n| --- | --- | ---: | ---: | ---: |\n'
    for target in ('COVID19','FLU_A','FLU_B'):
        for mode in ('raw','trailing7','difference1'):
            r=next(r for r in results if r['symptom']=='symptom.fever.patients' and r['laboratory']==f'laboratory.{target}.positive_patients' and r['mode']==mode and r['lag']==0)
            fmt=lambda v:'N/A' if v is None else f'{v:.4f}'
            text+=f'| Fever / {target} positive patients | {mode} | {r["n_pairs"]} | {fmt(r["pearson"])} | {fmt(r["spearman"])} |\n'
    d=delays['first_finalized_delay_hours']
    text+=f'\n## Reporting delay\n\nFirst finalized collection-to-availability delay: n={d["n_available"]} target-result items, mean {d["mean"]:.3f} hours, median {d["median"]:.3f} hours. {delays["right_edge_notifications_outside_visit_period"]} first-finalized notifications occur beyond the visit-period endpoint. They remain in the event audit, not folded into November or used to invent future symptom observations. Shared panels share timestamps, so these are item-weighted rather than independent patient samples.\n'
    text+='''
Reporting-delays.svg reuses the verified equal-12-hour-bin renderer. reporting-evidence.json retains synthetic patient, encounter, result IDs and correction histories. reconciliation.json independently checks all 183 source days and the exact instant before/at SYN-SW-R00001's correction. Latest collection-date revisions and original first notifications are intentionally different definitions. Delays can mechanically move evidence to later dates; this dataset cannot separate that mechanism from a biological symptom lead.

## Statistical validity and limitations

Sparse integer counts, tied ranks and small patient/test denominators make coefficients unstable. Visits and testing volumes rise under the generator; shared volume can produce associations. Testing volumes are included as comparators, not used to infer testing propensity from incompatible dates. Rates and differences are descriptive sensitivities, not validated adjustment.

Missingness is non-random and differs across lag-specific pairs. Strict rolling means lose windows; differencing loses neighbors of gaps. Repeated patients, serial dependence, weekday composition, shared trends and overlapping smoothers prevent treating days as independent samples. Thousands of comparisons across modes/methods/lags yield chance extrema. The heatmap fixes lag zero rather than selecting maxima. No Phase 5.2 threshold was optimized.

The generator has shared encounters/PRNG assumptions, forced fixtures, deterministic coverage and discrete reporting delays, with no infection trajectory or outbreak labels. Positive lags lose future observations at the right edge. Later corrections and coverage audits would not necessarily have been known historically. Trailing smoothing does not repair unverified symptom ingestion histories or leakage.

Correlation does not establish causation: shared volume or generation rules can cause both series to move. Forecasting requires time-ordered independent validation using information genuinely available at each prediction time; none is demonstrated here. No significance, outbreak sensitivity/specificity or individual scores are reported.

## Artifacts, architecture and practice

[Interactive lag tool](interactive.html) uses actual synthetic arrays and precomputed coefficients. Choose signal, lab measure, mode and lag; inspect exact unscaled pairs and both dates. Each overlay series is independently normalized for display, not a common-unit comparison. Observed notification options are explicitly labelled; no illustrative simulation is passed off as a finding.

[Gallery](charts.html) contains raw/smoothed/differenced cross-correlation plots, fixed zero-lag heatmap, exact pair-count plots, raw-versus-smoothed count overlays and delay distributions. results.json contains every combination, both methods, n and null reasons. prepared-series.json preserves arrays, units, date bases and weekday summaries; source-measures.json retains source measures.

preparation.py reuses validated research_days, series_catalog and rolling_mean; statistics.py isolates date alignment, tied ranks, Pearson and support rules; visualization.py draws SVG/HTML; __main__.py coordinates preparation, reconciliation and artifacts; report.py explains results. Production imports none of this package.

From backend run ../.venv/bin/python -m research.leadlag and then the same command with --check for read-only byte comparison. manifest.json records input/output hashes. Practise on disposable lists: a lag +2 pair must use a lab date exactly two days after the symptom date. Insert a missing date and verify it is never compressed. Manually average tied ranks, compare raw and smoothed arrays, and trace a correction boundary. Never regenerate the source to improve a result.

## Phase 5.4 recommendation

Proceed only as a separately approved methods exercise with predeclared questions, support requirements and an information-availability contract. Do not use this synthetic dataset to claim calibrated alarms or real-world early-warning performance. Reliable inference requires independently governed longitudinal data with verified ingestion/revision histories, adequate duration, stable denominators and independent validation. Phase 5.4 has not started.

See ../phase-5.3-review.md and ../phase-5.3-verification.json for modified files and executed checks.
'''
    return text.encode()
