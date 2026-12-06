# Phase 5.3 completion review

Phase 5.3 is complete for review. No causal, forecasting or real-world early-warning capability is established. Phase 5.4 has not started.

## Deliverables

- [English report and beginner learning guide](phase-5.3/report.md)
- [Interactive lag adjustment with exact date pairs](phase-5.3/interactive.html)
- [Standalone chart gallery](phase-5.3/charts.html)
- [All 10,440 lag records, both methods and valid-pair counts](phase-5.3/results.json)
- [Prepared arrays and weekday context](phase-5.3/prepared-series.json), [autocorrelation](phase-5.3/autocorrelation.json) and [original measures/denominators](phase-5.3/source-measures.json)
- [Reporting-delay and revision evidence](phase-5.3/reporting-evidence.json), [independent source reconciliation](phase-5.3/reconciliation.json) and [artifact hashes](phase-5.3/manifest.json)
- [Executed verification](phase-5.3-verification.json)

## Design decisions

All 60 Phase 5.2 configurations were reviewed and retained without choosing a preferred threshold. Every symptom count/rate is compared with all three pathogens' positive-patient counts, definitive test volumes and test positivity. There are 7,830 collection-date lag/mode records and 2,610 separately labelled observed-notification records, with Pearson and Spearman for each.

The minimum is 30 valid pairs per coefficient, a descriptive support floor rather than a statistical inference guarantee. No calendar compression, pair-count padding, parameter optimization or missing-as-zero substitution is used. Strict trailing-seven-day means preserve gaps; adjacent differences require two supported neighboring days. Positive k always pairs symptom t with laboratory t+k.

Availability-feed completeness cannot be established. Consequently complete report-date patient totals remain null; only explicitly observed first-finalized positive target-item messages are compared. Their units differ from collection-date distinct patients. Those coefficients are evidence sensitivities, not equivalent complete-total comparisons.

## Concrete findings, without choosing maxima

The following predeclared lag 0/+1 examples use raw fever patient counts. They illustrate sensitivity to date basis, units and support; they do not demonstrate a symptom lead.

| Laboratory measure | Lag | Valid pairs | Pearson | Spearman |
| --- | ---: | ---: | ---: | ---: |
| COVID-19 distinct positive patients, collection date | 0 | 162 | 0.250526 | 0.281794 |
| Same collection measure | +1 | 161 | -0.020116 | -0.010356 |
| COVID-19 observed first-positive notification items | 0 | 179 | -0.053832 | -0.028729 |
| Same observed notification measure | +1 | 178 | 0.124744 | 0.105139 |

First-finalized availability has mean delay 28.453 hours and median 20 hours across 1,491 collected target-result items; 11 notifications extend beyond November 30. Different grains, delayed notifications, later corrections and unsupported report-date completeness prevent attributing differences to earlier disease activity. Synthetic timing rules alone can move evidence later.

Fever's lag-one Pearson autocorrelation changes from 0.023411 (raw, n=174) to 0.897337 (trailing-seven-day mean, n=144). Adjacent differences yield -0.516351 (n=169). This illustrates how transformations themselves alter dependence, without claiming a causal effect of smoothing or independent-observation significance. Shared patients, calendar support and changing volumes remain relevant.

## Modified-file summary

Only the following new paths belong to this phase. Earlier working-tree changes were preserved.

| Path | Purpose |
| --- | --- |
| backend/research/leadlag/__init__.py | Offline research package |
| backend/research/leadlag/preparation.py | Validated daily series, transformations and first-notification/revision evidence |
| backend/research/leadlag/statistics.py | Calendar alignment, tied ranks, Pearson, Spearman, support and differencing |
| backend/research/leadlag/visualization.py | Standalone cross-correlation, heatmap, pair counts, overlays and interactive tool |
| backend/research/leadlag/report.py | Research report, findings, statistical guide and limitations |
| backend/research/leadlag/__main__.py | Reproducible CLI, audits, complete comparison grid and manifest |
| backend/tests/test_surveillance_leadlag.py | Seven regression tests covering statistics, alignment, missingness, revisions, source agreement and reproducibility |
| docs/surveillance/phase-5.3/ | 18 reproducible artifacts |
| docs/surveillance/phase-5.3-review.md | Completion review and modified-file summary |
| docs/surveillance/phase-5.3-verification.json | Final executed checks |

## Verification and reproduction

From backend run ../.venv/bin/python -m research.leadlag --check. The regression test also builds every artifact twice, compares bytes, checks all source measures against Phase 5.1, retains all Phase 5.2 configurations and independently checks source notification selection. Reconciliation retains synthetic IDs and both sides of the historical correction boundary. Every SVG is XML-parsed.

The local interactive tool was checked in the native browser. Changing lag from 0 to +1 changed the first pair from June 1/June 1 to June 1/June 2, changed supported n from 162 to 161, and displayed the exact precomputed coefficients above. Overlay and table updated together. Actual research arrays are used; the random known-shift test is a separately labelled teaching fixture, not a research result.

Final full-suite results and protected-file/frozen-v4 checks are in phase-5.3-verification.json. No production API/frontend changes or build are claimed. No dependencies installed, source regeneration, commits or pushes occurred.

## Recommendation

Proceed to Phase 5.4 only after separately approving a specific methods question and historical availability contract. This dataset cannot validate surveillance alarms or early-warning performance. Independent governed data, verified ingestion/revision histories, adequate duration, stable denominators and time-ordered validation are prerequisites for those claims. Stop for review.
