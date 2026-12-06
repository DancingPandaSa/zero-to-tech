# Phase 5.1 completion review

Phase 5.1 is complete for review. This is descriptive synthetic population-level research. The current generator does not contain a latent infection trajectory or validated symptom-to-pathogen lead, so these results cannot establish useful early-warning capability. Phase 5.2 has not started.

## Deliverables

- [Research report and statistical learning guide](phase-5.1/report.md): definitions, descriptive statistics, weekday summaries, generation biases, temporal leakage, limitations and Phase 5.2 recommendations.
- [Figure gallery](phase-5.1/charts.html): six standalone SVG figures covering symptom counts/rates, pathogen activity/testing/positivity, historical availability, independent feed coverage and reporting delays.
- [Source audit](phase-5.1/audit.json) and [source reconciliation](phase-5.1/reconciliation.json): independent raw-record checks for all 183 calendar dates, five symptom/syndrome count and rate series, and three pathogens. Six detailed examples retain synthetic patient/encounter IDs; correction evidence includes the instant before and at revision availability.
- [Daily analysis CSV](phase-5.1/daily-series.csv), [JSON](phase-5.1/daily-series.json), [descriptive statistics](phase-5.1/descriptive-statistics.json) and [historical vintages](phase-5.1/historical-vintages.json).
- [Artifact manifest](phase-5.1/manifest.json) and [verification results](phase-5.1-verification.json).

## Findings and interpretation

The source covers June 1–November 30, 2026: 183 days, 600 unique synthetic patients and 900 encounters. There are 1,706 logical laboratory result items and 1,992 revision rows. At the fixed December 6 source snapshot, symptom coverage is complete on 179 days, partial on two and missing on two. Laboratory collection-feed coverage is complete on 166 days, partial on seven, missing on four and unknown on six.

Latest logical results include 181 pending and 34 cancelled items. Forty corrected results include positive retractions. First-finalized collection-to-availability delay has median 20 hours and mean 28.453 hours across 1,491 collected finalized items, including indeterminate results. Panel targets share timestamps, so this is an item-weighted description rather than independent patient observations.

Historical completeness differs sharply from retrospective completeness: laboratory coverage is unknown at every D+1 midnight cutoff, and no D+3 cutoff establishes complete daily totals. The final day's D+7 cutoff exceeds the source snapshot and stays right-censored. Observed evidence is retained separately throughout; absence of visible evidence does not establish a true zero or an untested patient.

For illustration, supported daily fever counts average 1.335 patients over 179 complete days. This sparse generated distribution is not hospital prevalence. Daily symptom-rate denominators are evaluated patients for each symptom; test positivity denominators are definitive target-result items. Repeated specimens and repeated patients therefore have intentionally different counting units. Full precision, numerator/denominator rules and all requested series are in the report and machine-readable outputs.

## Modified-file summary

Only the following new files were added for this phase. Existing working-tree changes from earlier phases were preserved.

| New path | Purpose |
| --- | --- |
| `backend/research/surveillance/__init__.py` | Isolated research package |
| `backend/research/surveillance/analysis.py` | Validated daily counts, explicit rate denominators, strict trailing means, descriptive statistics and historical snapshots |
| `backend/research/surveillance/audit.py` | Independent raw-record reconciliation, feed/revision/delay profiles and synthetic source examples |
| `backend/research/surveillance/charts.py` | Dependency-free standalone SVG figures with null gaps |
| `backend/research/surveillance/report.py` | English report and local figure gallery |
| `backend/research/surveillance/__main__.py` | Reproducible offline command, CSV/JSON output and input/output hashes |
| `backend/tests/test_surveillance_research.py` | 19 regression tests including missingness, denominators, revisions, historical cutoffs, reconciliation and production isolation |
| `docs/surveillance/phase-5.1/` | 15 reproducible research artifacts |
| `docs/surveillance/phase-5.1-review.md` | Completion review and modified-file summary |
| `docs/surveillance/phase-5.1-verification.json` | Final verification evidence |

No production router, API contract, frontend component, source dataset, coverage record, frozen extractor or practice file was edited. No dependencies were installed and nothing was committed or pushed.

## Verification

| Check | Result |
| --- | --- |
| Full backend `python -m pytest -q` | 404 passed; one existing OpenTelemetry deprecation warning |
| Frontend `npm test` | 43 passed |
| Research `python -m research.surveillance --check` | All 15 declared artifacts match regenerated bytes |
| Independent output-directory run | All 15 files byte-identical |
| Phase 1 generator `--check` | Passed, read-only source regeneration comparison |
| Coverage generator `--check` | Passed, read-only deterministic supplement comparison |
| Protected-file SHA-256 comparison | All 150 phase-start protected files unchanged |
| Frozen v4 manifest | All seven frozen rule/module hashes match |
| Source-to-analysis reconciliation | All 183 dates passed |
| `git diff --check` | Passed |
| Figure inspection | Standalone SVGs reviewed in the native browser; final coverage label and equal 12-hour histogram bins checked |

No frontend production build was needed or claimed: this phase adds offline research outputs and does not modify the application. Existing frontend regression tests were nevertheless run. Automated figure tests also parse SVGs and check missing-value path breaks and histogram count conservation.

## Reproduce and practise

From `backend/`, run `../.venv/bin/python -m research.surveillance --check` for a read-only check, or use `--output-dir /tmp/germ-lab-research-copy` to create an independent copy. The main report traces the actual repository, service, research functions and statistical formulas. Begin with June 15's genuine zero counts and undefined zero-denominator rates, then compare partial-feed days, historical snapshots and the explicit correction boundary.

Before Phase 5.2, approve an estimand and information cutoff, a supported-day policy and a predeclared temporal evaluation design. Real-world early-warning evidence requires independently governed data and validation; these synthetic correlations must not be interpreted as epidemiological evidence or individual risk.
