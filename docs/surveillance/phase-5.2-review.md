# Phase 5.2 completion review

This phase implements an isolated, reproducible statistical baseline framework. It preserves the Phase 5.1 conclusion: the dataset supports descriptive methods exercises and cannot establish early-warning capability. Phase 5.3 has not started.

## Deliverables

- [Research report, all configurations and beginner learning guide](phase-5.2/report.md)
- [Standalone figure gallery](phase-5.2/charts.html), including ten baseline figures and one comparison chart
- [Full daily calculations](phase-5.2/analysis.json) and [configuration comparison](phase-5.2/comparison.json)
- [Independent source reconciliation](phase-5.2/reconciliation.json) and [source patient measures and denominators](phase-5.2/source-measures.json)
- [Reproducibility manifest](phase-5.2/manifest.json)

## Results worth reviewing

All 60 configurations are retained. Under the explicit 100% historical-window support requirement, fever patient counts have 113 evaluable days with a 14-day window, 62 with a 28-day window and only 16 with a 56-day window. The corresponding unavailable days are 70, 121 and 167 out of 183. A longer baseline is therefore not automatically preferable.

Fever count exceedances at mean + 2 SD are 9/113 (7.96%), 5/62 (8.06%) and 2/16 (12.50%). At mean + 3 SD they are 1/113, 1/62 and 0/16. These fractions have different supported dates and denominators; they are not detection sensitivity or outbreak probabilities. Four unavailable symptom-feed days invalidate many later historical windows rather than becoming zeros.

Fever rates additionally lose days with unavailable evaluated-patient denominators: the 14-day rate configuration has 84 evaluable days versus 113 for counts. Fourteen-day ILI count baselines have 29 zero-SD windows, illustrating the limitations of Z-scores for sparse data. Thresholds remain mathematically defined in those windows; Z-scores remain null.

Weekday statistics are preserved for every count and rate series under `weekday` in analysis.json, with supported sample sizes and missingness. These describe generated data rather than justify a weekday adjustment. No parameters are chosen from these retrospective results.

## Architecture and modified files

Only these new paths were added for Phase 5.2; existing working-tree changes were preserved.

| Path | Purpose |
| --- | --- |
| `backend/research/baselines/__init__.py` | Isolated research package |
| `backend/research/baselines/statistics.py` | Small baseline, calendar evaluation and configuration-summary functions |
| `backend/research/baselines/figures.py` | Baseline/threshold lines, exceedance markers and availability strips |
| `backend/research/baselines/__main__.py` | Validated data preparation, source reconciliation, reproducible artifacts and CLI |
| `backend/research/baselines/report.py` | Methods, actual calculations, comparison and learning guide |
| `backend/tests/test_surveillance_baselines.py` | Known statistics, date boundaries, current/future exclusion, null coverage, zero SD, strict thresholds, denominator, reproducibility and source tests |
| `docs/surveillance/phase-5.2/` | 18 generated research artifacts |
| `docs/surveillance/phase-5.2-review.md` | Review, modified-file summary and limitations |
| `docs/surveillance/phase-5.2-verification.json` | Executed verification results |

No production API, frontend component, previous research artifact, dataset, coverage metadata, frozen extractor or practice file was modified. No additional dependencies, commit or push.

## Reproduction and verification

From backend, run `../.venv/bin/python -m research.baselines --check`. It recomputes all artifacts and compares bytes without writing. The regression suite also builds artifacts twice, compares all bytes and checks every source symptom measure against Phase 5.1.

The independent raw-source reconciliation checks all 183 dates and retains synthetic patient/encounter IDs and laboratory correction boundaries. Statistical examples in report.md give actual evaluation dates, history boundaries, supported n, mean, median, SD, Z and thresholds; source-measures.json provides the original daily numerator/denominator evidence.

Final test counts and protected-file checks are recorded in [verification results](phase-5.2-verification.json). Standalone fever baseline charts were visually reviewed in the native browser: gaps, threshold markers and availability strips render correctly. SVG XML parsing covers all generated figures. No frontend build is claimed because the application was not changed; its existing tests were run.

## Limitations and recommendation

All results are retrospectively corrected source-snapshot statistics. Symptom observation timestamps do not establish ingestion/revision availability. Excluding current and future dates is necessary but insufficient to claim a leakage-free historical simulation. Laboratory revisions are not baseline inputs and are not used to validate symptom exceedances.

Proceed to Phase 5.3 only after a separately approved, predeclared methods objective and information-cutoff policy. Real-world performance evaluation requires independent labels and governed longitudinal data with verified ingestion histories and stable denominators. There is no evidence here for a clinical threshold, individual prediction or validated early-warning system. Stop for review.
