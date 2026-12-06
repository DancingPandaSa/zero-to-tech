"""English research and learning guide."""
import json


def report(series, comparison):
    text = '''# Phase 5.2 — Statistical baseline and threshold research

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
'''
    for c in comparison:
        ratio = 'N/A' if c['exceedance_proportion'] is None else f'{100*c["exceedance_proportion"]:.2f}%'
        text += f'| {c["series"]} | {c["window"]} | {c["multiplier"]} | {c["evaluable_days"]} | {c["unavailable_days"]} | {c["exceedances"]}/{c["evaluable_days"]} | {ratio} | {c["zero_sd_baselines"]} |\n'
    text += '\n## Actual calculations\n\nEach example retains the exact historical boundaries, supported n, mean, median, sample SD, Z and thresholds. Full histories are in analysis.json.\n'
    for key, entry in series.items():
        p = next((p for p in entry['windows']['14'] if p['z_score'] is not None), None)
        text += '\n'+key+': '+json.dumps(p, sort_keys=True)+'\n'
    text += '''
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
'''
    return text
