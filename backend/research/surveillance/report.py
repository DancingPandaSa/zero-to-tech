"""Deterministic English research/learning report; all numeric findings come from outputs."""
from html import escape
from .analysis import SYMPTOMS, LABELS
from schemas.surveillance import PATHOGENS


def number(value, fraction=False):
    if value is None:return 'N/A'
    return f'{value*100:.1f}%' if fraction else f'{value:.3f}'.rstrip('0').rstrip('.')


def markdown(audit,catalog,rows):
    profile=audit['source_validation']['profile'];dates=audit['date_semantics']
    lines=['# Phase 5.1 — Exploratory Surveillance Research','',
        '**Synthetic population-level methods research only. No early-warning or predictive capability is established.**','',
        '## Suitability assessment','',
        audit['suitability'],
        'The generator has no latent infection trajectory or designed symptom-to-pathogen lead. Shared visits, simulated testing, artificial report delays and deterministic outages can create apparent temporal relationships without biological meaning. No correlations, lag selection, forecasts, anomaly thresholds or individual scores are fitted in this phase.','',
        '## Reproduce this analysis','',
        'From `backend/`, using the existing virtual environment:','',
        '```sh','../.venv/bin/python -m research.surveillance',
        '../.venv/bin/python -m research.surveillance --check',
        '../.venv/bin/python -m research.surveillance --output-dir /tmp/germ-lab-research-copy','```','',
        'The first command writes only these isolated research artifacts; the second regenerates them in memory and compares every declared output byte. It never regenerates the source data. No packages are installed. Source hashes and output hashes are recorded in `manifest.json`. A separate verification run compares two output directories.','',
        '## Source and data-quality audit','',
        f"The manifest covers **{dates['visit_start']} through {dates['visit_end']}** ({len(rows)} calendar days), in {dates['reporting_timezone']}. The fixed information snapshot is **{dates['snapshot_at']}**.",
        f"There are **{profile['patients']} unique synthetic patients, {profile['encounters']} encounters, {profile['symptom_records']} symptom records, {profile['logical_lab_results']} logical result items and {profile['laboratory_revision_rows']} laboratory revision rows**. Repeat patient-day groups: {profile['repeat_patient_day_groups']}; extra same-patient/day encounters: {profile['extra_encounters_on_repeat_patient_days']}.",
        f"Specimen timestamps span {dates['specimen_collection_start']} to {dates['specimen_collection_end']}; the last available laboratory record is {dates['last_available_record']}. {len(audit['outside_collection_period_result_record_ids'])} latest collected result items fall outside the visit-period collection analysis. Their IDs are retained in the audit, not silently included under another day.",'',
        '| Feed at source snapshot | Complete | Partial | Missing | Unknown |','| --- | ---: | ---: | ---: | ---: |']
    for label,key in [('Symptom/visit','symptom_coverage_days'),('Collected laboratory results','laboratory_coverage_days')]:
        counts=audit[key];lines.append(f"| {label} | {counts.get('complete',0)} | {counts.get('partial',0)} | {counts.get('missing',0)} | {counts.get('unknown',0)} |")
    lines += ['',f"Latest logical-result statuses: {audit['latest_result_statuses']}. Latest values: {audit['latest_result_values']}.",
        f"Uncollected latest result items: {audit['latest_uncollected_result_items']} across {audit['latest_uncollected_orders']} orders. They have no specimen date and are not assigned a zero or negative result on an invented collection day.",
        f"Correction directions across revisions: {audit['correction_directions']}.",
        f"Repeat encounters preceding their primary timestamp by generator ordering: {len(audit['repeat_encounters_before_primary_timestamp'])}. They are not repaired or inferred into episodes. IDs are retained in the audit.",
        'The collected-result audit is independent of the symptom feed and is not a complete order inventory. Presence of a row never establishes coverage. Absence of an order cannot establish an untested patient. `audit.json` includes validation profiles, monthly observed volumes, test methods, visit types, report delays, revisions and observed availability-date notifications.','',
        '## Numerators, denominators and date definitions','',
        '| Measure | Numerator / observation | Denominator | Date and availability |',
        '| --- | --- | --- | --- |',
        '| Daily symptom count | Distinct patients with present, current, self symptom in a visible linked encounter | None | Visit date; symptom observed_at <= cutoff |',
        '| Daily symptom rate | Same distinct positive symptom patients | Distinct visit patients with at least one present OR absent, current, self record for that symptom | Visit date; unknown, uncertain, past, resolved and non-self evidence do not enter this denominator |',
        '| ILI count | Distinct patients with at least one qualifying prototype ILI encounter | None | Visit date; existing assess_ili logic, including historical temperature visibility |',
        '| ILI rate | ILI-positive patients | Distinct patients with a met OR not_met ILI encounter | Visit date; insufficient-only patients excluded, not treated as negatives |',
        '| Positive patients | Distinct patients with a final/corrected positive for the target, latest visible revision per logical result | None | Specimen collection date |',
        '| Test volume | Collected logical target-result items; unique specimens also separately counted | None | Collection date; a three-target panel contributes three test items but one specimen |',
        '| Test positivity | Positive definitive logical result items for that target | Positive + negative definitive result items for the same target | Collection date; indeterminate, pending, cancelled and uncollected items excluded |',
        '| First finalized notifications | First finalized logical result item, including indeterminate | None | available_at date; observed messages only, no verified report-date feed completeness |','',
        'These symptom rates describe the definitely evaluated subset, not all visitors or a hospital population. Denominator composition changes when assessment states change; missing assessments are not negative findings. At least one positive wins when a patient has positive and negative symptom records in different same-day encounters. For ILI, a met encounter wins but all required criteria must hold within one encounter.','',
        'ILI retains the approved prototype rule: acute respiratory illness present, measured temperature at least 38 C, current self cough, and onset 0–10 calendar days before the same encounter. It is not confirmed influenza. The full approved operational definition remains in [Phase 4.1](../phase-4.1-definitions.md).', '',
        'For repeat laboratory specimens, each logical target-result item contributes once to item positivity, while a patient contributes once per target/collection day to positive-patient counts. A correction replaces the older revision of the same logical result, including positive retractions. Multiple targets can count the same patient in different series. Summed daily patients are patient-days, not period-unique patients.','',
        'Complete `value` is null on incomplete coverage. `observed_count` or `observed_numerator`/`observed_denominator` retain source evidence separately. Rate values also stay null when their denominator is zero. In CSV, empty cells represent null, not numeric zero; every row is labelled synthetic. A complete-feed zero patient day remains zero; a day without testing has unavailable positivity.','',
        '## Descriptive statistics','',
        'Statistics below use supported complete-data days only. Rates and their sample standard deviations are displayed as percentages/percentage points. The raw JSON/CSV retains fractions and full precision. Missing percentages use all calendar days. They describe availability, not random missingness.','',
        '| Series | Supported days | Missing | Mean | Median | Sample SD | Supported 7-day means |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    main=[f'symptom.{key}.{metric}' for key in SYMPTOMS for metric in ('patients','rate')]
    main += [f'laboratory.{key}.{metric}' for key in PATHOGENS for metric in ('positive_patients','definitive_items','test_positivity')]
    for key in main:
        entry=catalog[key];d=entry['description'];pct=entry['unit']=='fraction'
        lines.append(f"| {entry['label']} | {d['n_available']} | {number(d['missing_proportion'],True)} | {number(d['mean'],pct)} | {number(d['median'],pct)} | {number(d['sample_standard_deviation'],pct).replace('%',' pp') if pct else number(d['sample_standard_deviation'])} | {entry['rolling_description']['n_available']} |")
    lines += ['',
        'All 31 series, ranges and weekday groups are in `descriptive-statistics.json`. Means/medians of daily rates are unweighted daily summaries; they are not a pooled positive-item ratio or pooled patient prevalence. Sparse counts and small evaluated denominators make percentages volatile.','',
        '### Day-of-week and testing context','',
        'Each weekday is grouped using the reporting timezone. `day_of_week` records n_total, n_available, missingness, mean, median and sample SD for every series. Unequal weekday coverage is retained. Differences are descriptive, not significance tests or evidence of workweek effects. The generator has no explicit weekday mechanism.','',
        '| Month | Observed unique visit patients | Encounters | Collected target items | Unique specimens | Complete lab days |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in audit['monthly_observed_context']:
        lines.append(f"| {row['month']} | {row['observed_unique_visit_patients']} | {row['observed_encounters']} | {row['observed_collected_test_items']} | {row['observed_unique_specimens']} | {row['lab_complete_days']} |")
    lines += ['', '### Weekday descriptive patterns', '',
        'Unweighted daily means below retain their own supported n. These are synthetic sample differences, not tested weekday effects.', '',
        '| Weekday | Fever patients mean (n) | Fever evaluated-patient rate mean (n) | COVID-19 definitive test items mean (n) | COVID-19 test positivity mean (n) |',
        '| --- | ---: | ---: | ---: | ---: |']
    for weekday in ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'):
        values=[]
        for key in ('symptom.fever.patients','symptom.fever.rate','laboratory.COVID19.definitive_items','laboratory.COVID19.test_positivity'):
            entry=catalog[key];d=entry['day_of_week'][weekday]
            values.append(f"{number(d['mean'],entry['unit']=='fraction')} ({d['n_available']})")
        lines.append('| '+weekday+' | '+' | '.join(values)+' |')
    lines += ['',
        'Monthly figures are explicitly observed context, not complete-month totals. Test method and visit-type mixes are in the audit. We do not divide collection-date tests by visit-date visitors to infer testing propensity: these are different temporal grains, and complete order ascertainment is absent.','',
        '## Exploratory figures','',
        'Standalone SVG figures use deterministic standard-library rendering. No plotting dependency or external asset is required. Open [the figure gallery](charts.html) for full-size figures. Each figure states synthetic-only limitations.','',
        '- [Symptom counts](symptom-counts.svg): distinct patients by visit date.',
        '- [Symptom rates](symptom-rates.svg): positive patients / definitely evaluated patients.',
        '- [Laboratory counts, test volumes and positivity](laboratory-series.svg): separate units by collection date.',
        '- [Historical observed evidence](historical-availability.svg): same collection dates, different available-at cutoffs.',
        '- [Coverage timeline](coverage-timeline.svg): independent feeds and fixed-lag snapshots.',
        '- [Reporting-delay histograms](reporting-delays.svg): one observation per logical finalized result item.','',
        'Gray lines are daily supported values and colored lines are strict trailing seven-calendar-day arithmetic means. Every one of the seven values must be available; leading incomplete windows, coverage gaps and zero-denominator rate days break lines. No shortened windows, interpolation or row deletion bridges a gap. Counts include genuine zero days. Rate means are unweighted daily-rate means, not seven-day pooled positivity. Histograms show half-open delay bins and conserve the number of logical results.','',
        'The historical figure is explicitly **observed evidence**, not a complete-count time series. A zero observation means no visible positive evidence at that cutoff, not a verified zero total. Other figures use complete values and preserve nulls.','',
        '## Temporal analysis readiness','',
        '| Historical cutoff for collection day D | Collection-feed status days | Cutoffs beyond source snapshot |',
        '| --- | --- | ---: |']
    for lag in ('1','3','7'):
        row=audit['historical_snapshot_coverage'][lag]
        lines.append(f"| D+{lag}, 00:00 inclusive | {row['laboratory_status_days']} | {row['right_censored_days']} |")
    lines += ['',
        'D+1 means the next midnight, inclusive, in Asia/Taipei. This lets the visit day close using the existing service contract; it is not an unspecified end-of-day estimate. D+3 and D+7 are fixed research information cutoffs relative to day start, not the Phase 4 cohort follow-up definition and not forecast horizons. Cutoffs after the source snapshot are unavailable; they are not silently clamped back to the snapshot.','',
        'The lab audit reconciles eligible complete collection feeds at D+5 midnight. Consequently no D+1 or D+3 collection-day feed is complete. Contemporaneous positive counts cannot be treated as fully ascertained outcomes. D+7 still has explicit outages and right censoring. Symptom histories only have observation times, not verified ingestion or revision histories, so their historical availability remains a proxy.','',
        '### Reporting delays and revisions','',
        '| Delay in hours | Logical items | Mean | Median | Sample SD | Min | Max |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for label,key in [('Collection → first finalized availability','first_finalized_availability'),('Collection → latest finalized availability','latest_finalized_availability'),('Result → first availability','result_to_first_availability'),('Visit → collection','visit_to_collection')]:
        d=audit['reporting_delays_hours'][key]
        lines.append(f"| {label} | {d['n_available']} | {number(d['mean'])} | {number(d['median'])} | {number(d['sample_standard_deviation'])} | {number(d['minimum'])} | {number(d['maximum'])} |")
    lines += ['',
        'Shared specimens/panels can share timestamps, so these item-weighted delays are not independent patient samples. Delayed results and corrections move known evidence through time while leaving collection dates unchanged. `reconciliation.json` shows SYN-SW-R00001 immediately before and at its V2 availability, with synthetic IDs and selected revision evidence.','',
        '### Issues to resolve before lead-lag research','',
        '- **Date basis:** symptoms use visits, lab activity uses collection, notifications use availability. Onset dates remain separate day-precision fields. A report-date delay is not a biological lead.',
        '- **Look-ahead:** source-snapshot corrected counts and collection-feed audits would not have been known at earlier cutoffs. Later corrections must not backfill a historical predictor or outcome without explicit retrospective labelling.',
        '- **Right censoring:** a requested information cutoff can exceed the fixed source snapshot; specimen records outside the covered collection period are separately audited. Late-period patients also arise from the generator\'s repeat-visit process.',
        '- **Testing and ascertainment:** tests, panel sizes, definitive-result denominators, visit types, missing assessments and feed availability vary. No complete order inventory exists, so untested rates or true testing propensity are not estimable.',
        '- **Weekday effects:** sample sizes and coverage differ by weekday. Any observed pattern may be chance or the deterministic feed calendar, not an operational or clinical effect.',
        '- **Serial dependence:** repeated patients, shared panels, overlapping rolling means and calendar gaps prevent treating all daily observations or result items as independent samples.',
        '- **Temporal leakage:** rolling means here are trailing, never centered. A future experiment must use time-ordered splits, predeclared lags, fixed information cutoffs and only training-derived transformations; no random row split across time.',
        '- **Shared synthetic assumptions:** common encounter schedules and one PRNG stream influence both series. Symptom documentation is generated about ten minutes after visits, collection usually about 45 minutes after visits, and results later. Apparent symptom precedence can be a programmed clock artifact.','',
        '## Synthetic generation biases','',
        'These observations come from reading `backend/scripts/generate_surveillance.py::generate_dataset` and `add_order`, without rerunning or altering their seed or records:','',
        '- Fixed 600 patients and 900 encounters. First primary visits avoid the last five days; 30 deliberate same-patient/day repeats and later visits sampled on the same or a later date than the primary visit alter late-period composition. Same-date repeat timestamps can precede the primary timestamp; the count and IDs are audited. This is not a stable random hospital sample.',
        '- Four marginal symptoms follow the same random state process as other symptoms (present/absent/uncertain weights 30/62/8), with assessment completeness weighted 80/15/5 and separate random temperature, ARI and onset fields. There is no latent disease trajectory linking them.',
        '- Most ordinary encounters have an order with probability 0.72; ordinary panels are full three-target panels with probability 0.75, otherwise one target. Random lifecycle weights are 85 final, 12 pending, 3 cancelled; ordinary finalized values use weights 20 positive, 76 negative, 4 indeterminate. These are generator settings, not observed clinical probabilities.',
        '- Named beginning-of-period fixtures force negative, pending, no-order, multiple-target, corrected and ILI boundary examples. A repeat fixture also receives a forced symptom profile. They deliberately create educational scenarios rather than representative associations.',
        '- Every 41st random logical-result serial can force a correction, and some order serials have pending-to-final histories. Delays are discrete choices, not an estimated clinical delay process.',
        '- Symptom outages, partial days and a June 15 true-zero day are forced. Supplemental lab coverage uses separate date-ordinal schedules (modulo 41, 31 and 23) and a fixed five-day reconciliation, independently of row presence. These gaps can generate artificial periodicity.',
        '- No contact network, outbreak propagation, staff roster, denominator population, biological incubation process, seasonal infection process or validated early-warning mechanism is represented.','',
        '## Learning guide: statistical techniques and actual code','',
        '1. **Validated loading:** `SurveillanceRepository.load` verifies source hashes, schemas and coverage assertions. `research/surveillance/analysis.py::research_days` reuses `SurveillanceService.trends` for patient counts. Research is never imported by production routers.',
        '2. **Counting grain:** sets deduplicate patients within each metric/day; logical result IDs deduplicate revisions. These are different units. `visible_context` resolves only revisions available at its cutoff. No daily-count join infers patient relationships.',
        '3. **Rates:** `rate_measure` divides a defined numerator by a defined positive denominator only on complete coverage. `research_days` separately constructs evaluated symptom-patient denominators and definitive test-item denominators. Zero denominators and unavailable coverage remain null.',
        '4. **Mean:** `statistics.mean` sums supported daily values and divides by their number. It is sensitive to extreme values and denominator composition. It is not an average over missing days filled with zero.',
        '5. **Median:** `statistics.median` gives the middle supported value (or mean of the middle pair), a descriptive center less sensitive to isolated large counts. It can be zero in a sparse supported series without proving no illness on missing days.',
        '6. **Sample standard deviation:** `statistics.stdev` uses the n−1 denominator to summarize spread around the supported mean. It is null below two values. It is descriptive spread, not a standard error, confidence interval or proof of independence.',
        '7. **Missing-data proportion:** `describe` reports unsupported values / all calendar rows. Read it alongside supported n and missing reasons. Rate missingness includes zero denominators; count missingness reflects coverage. Coverage missingness is deliberately non-random.',
        '8. **Seven-day average:** `rolling_mean` uses the current and preceding six calendar rows. A null anywhere makes the mean null. Keeping the daily calendar intact prevents gaps from becoming spurious adjacent observations. Overlapping windows share six days and are highly dependent.',
        '9. **Weekday grouping:** `series_catalog` describes each weekday separately using the reporting timezone, retaining supported/missing sample sizes. It does not test a weekday hypothesis or remove a weekday effect.',
        '10. **Historical vintages:** `historical_views` recomputes each day at D+1/D+3/D+7. Comparing these with source-snapshot corrections demonstrates reporting delay and leakage risks, not prediction. This metadata is in `historical-vintages.json`.',
        '11. **Independent checking:** `audit.py::reference_day` reads raw JSON and independently joins IDs, selects revisions and checks numerator/denominator patient sets. `reconciliation` checks all dates and retains six source examples plus the correction boundary.',
        '12. **Figures:** `charts.py` draws explicit axes, raw values and trailing means as standalone SVG. `path_segments` starts a new path after null. Histogram bins have equal 12-hour widths, are half-open and conserve their input count. SVG is a shareable vector artifact; `charts.html` is a local figure gallery, not a frontend application change.','',
        'To practise, inspect the June 15 row in JSON/CSV: supported counts can be zero but rates have denominator zero and value null. Compare a partial symptom day and an unknown lab day. Then inspect the same collection day at D+1 and the source snapshot, tracing logical result revisions in `reconciliation.json`. Try a new output directory or read-only `--check`; do not edit the source to manufacture a stronger relationship.','',
        '## Recommendations for Phase 5.2 — not implemented','',
        '1. Approve the estimand and information cutoff first: collection-date finalized activity versus report-date observed notifications require different targets and completeness contracts.',
        '2. Use this dataset only for methodological unit exercises. For scientific evidence, obtain an independently governed, sufficiently long dataset with verified ingestion histories, testing denominators, stable definitions and enough supported calendar windows. Do not retrofit the current synthetic data.',
        '3. Predeclare lag direction/range, outcomes, missing-data policy and seasonality adjustment. Require adequate paired supported days and report all tested lags; do not choose only a favorable correlation.',
        '4. Distinguish autocorrelation/shared testing volume from a cross-series relationship. Consider sensitivity to weekday composition, visit-type mix, rate versus count units, reporting lags, revisions and denominator changes before interpreting a lag.',
        '5. If later approved, use time-ordered holdouts or rolling-origin evaluation with transformations fitted on training history only, compare against simple baselines and quantify uncertainty with methods that respect serial dependence. No individual scores.',
        '6. Independent validation is required before any early-warning or outbreak claim. Any separate simulation with a known latent process must be newly versioned and approved, preserving these original records.','',
        '## Artifacts and limitations','',
        '`daily-series.json` / `.csv` retain dates, counts, observed evidence, numerator/denominator fields and nulls. `descriptive-statistics.json` contains all series, strict rolling means and weekday summaries. `audit.json` contains source profiles/delay/monthly context. `historical-vintages.json` preserves fixed information cutoffs. `reconciliation.json` contains synthetic source IDs and revisions. `manifest.json` binds source inputs and declared output hashes.','',
        'Only new research modules/tests and this isolated output directory are added. Existing API contracts, frontend components, datasets, coverage and practice files are untouched. Frozen extractor v4 is not invoked or changed. No new dependencies, commit or push.','',
        'Observed distributions, weekday differences, reporting curves and synthetic symptom rates are not real-world epidemiological evidence. This is a sparse six-month synthetic sample with intentional missingness, incomplete ascertainment, limited timing histories and no biological signal model. No inferential significance, medical prediction or validated surveillance alarm follows from these outputs. Stop for review after Phase 5.1; Phase 5.2 has not started.','']
    return '\n'.join(lines).encode()


def gallery(names):
    body=''.join(f'<section><h2>{escape(name.replace(".svg", "").replace("-", " ").title())}</h2><img src="{name}" alt="{escape(name.replace("-", " "))}: descriptive synthetic-data research figure"/></section>' for name in names)
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Synthetic surveillance research figures</title><style>body{font:16px Arial,sans-serif;max-width:1440px;margin:24px auto;padding:16px;color:#263346}img{width:100%;height:auto;border:1px solid #dce3eb}section{margin:30px 0}a{color:#245e97}</style>'
        '<h1>Phase 5.1: exploratory surveillance figures</h1><p>Synthetic data only. No early-warning capability or real-world epidemiological evidence is established.</p><p><a href="report.md">Research report and learning guide</a></p>'+body+'</html>\n').encode()
