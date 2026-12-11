# Phase 1 delivery and verification — 2026-12-06

Review status: Phase 1 ready for user review. Phase 2 not started.

## Added files

- `backend/schemas/surveillance.py`
- `backend/scripts/generate_surveillance.py`
- `backend/services/surveillance_validation.py`
- `backend/tests/test_surveillance_data.py`
- `backend/data/surveillance/encounters.json`
- `backend/data/surveillance/symptoms.json`
- `backend/data/surveillance/laboratory_results.json`
- `backend/data/surveillance/manifest.json`
- `backend/data/surveillance/quality_report.json`
- `docs/surveillance/README.md`
- `docs/surveillance/data-dictionary.md`
- `docs/surveillance/sample-records.json`
- `docs/surveillance/phase-1-review.md`

No existing application, practice, configuration, benchmark, clinical-rule or frontend
file was modified. No packages installed, system changes, commits or pushes performed.

## Quality report

Source: `backend/data/surveillance/quality_report.json`. Fixed seed 20261206; separate
fictional population; Asia/Taipei reporting; visit dates 2026-06-01 to 2026-11-30;
snapshot 2026-12-06T00:00:00+08:00.

| Check/profile | Result |
|---|---:|
| Integrity errors | 0 |
| Unique patients / encounters | 600 / 900 |
| Canonical symptom records | 5,922 |
| Lab revision rows / logical results | 1,992 / 1,706 |
| Repeated patient-day groups / extra encounters | 36 / 36 |
| Complete / partial / missing symptom assessments | 714 / 132 / 54 |
| Complete / partial / missing coverage days | 179 / 2 / 2 |
| Missing temperatures / episode onsets | 316 / 270 |
| Encounters without laboratory orders | 244 |
| Latest final / corrected / pending / cancelled lab items | 1,451 / 40 / 181 / 34 |
| Latest positive / negative / indeterminate lab items | 326 / 1,099 / 66 |
| Latest pending/cancelled lab items with no final value | 215 |
| Collected results with availability delay >24 hours | 687 |
| Encounters with multiple positive pathogens | 59 |
| ILI met / not met / insufficient encounters | 30 / 695 / 175 |
| Period unique patients with a current tracked symptom | 529 |

Lab item counts are not patient counts; ILI profile counts are encounters, not daily
deduplicated patient counts. Multiple-positive fixtures are not a validated co-infection
analysis. Intentional unknowns/missingness remain in source data and are not zero-filled.

## Verification commands actually executed

From `backend/`:

```sh
../.venv/bin/python -m scripts.generate_surveillance --write
../.venv/bin/python -m scripts.generate_surveillance --check
../.venv/bin/python -m pytest tests/test_surveillance_data.py -q
../.venv/bin/python -m pytest -q
```

- New source-data tests: 29 passed.
- Entire backend suite: 281 passed.
- Existing frontend `npm test`: 31 passed.
- Generator read-back and read-only regeneration comparison: passed.
- Seven frozen v4 source-file SHA-256 hashes match their existing freeze manifest.
- Existing archive and blind-dataset tests passed as part of the backend suite. No new
  blind-data authoring, evaluation claim or independent-validation claim was made.

Backend tests emitted one dependency deprecation warning from FastAPI telemetry's
OpenTelemetry import. No telemetry/dependency configuration was changed to suppress it.
No browser or UI build was needed: this phase adds no frontend or endpoint code.

## What review should establish before Phase 2

1. Inspect the exact linked samples in `sample-records.json` and the field dictionary.
2. Confirm the explicit operational ILI boundary: onset is 0 through 10 calendar days
   before the visit, inclusive; known failures take precedence over unrelated unknowns.
3. Review the count-vs-denominator distinction, unknown coverage behavior and complete-
   assessment denominator described in the README.
4. Approve Phase 2 separately. It will add one shared aggregation service and the three
   approved read-only endpoints; no such endpoints exist in this delivery.

The experimental seven-day linked-cohort window remains deferred. Lab-feed completeness,
episode linkage and result-grace-period requirements must be reviewed before Phase 4.
Neither conversion metrics nor predictions are available in Phase 1.
