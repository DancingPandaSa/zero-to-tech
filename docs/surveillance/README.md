# Symptom Watch — Phase 1 review

This document records the accepted Phase 1 delivery. The subsequent backend implementation,
current endpoints and learning guide are in [Phase 2](phase-2.md). Phase 1 source files and
its historical review report remain unchanged.

Phase 1 implements the synthetic data foundation only. No surveillance API routes, page,
navigation, patient-level conversion metrics or prediction features have been added.
Stop for review before Phase 2. Existing pages, Virus Tracker data, practice files and
frozen Symptom Extractor v4 remain unchanged.

## Files and responsibilities

| File | Input -> process -> output |
|---|---|
| `backend/schemas/surveillance.py` | JSON objects -> Pydantic field/lifecycle validation -> typed immutable records |
| `backend/scripts/generate_surveillance.py` | Fixed seed -> 600 identities / 900 explicit encounters and linked observations -> 3 source files, manifest and quality report |
| `backend/services/surveillance_validation.py` | Source records -> reference, duplicate, timestamp, revision and coverage checks -> quality report; also read-only snapshot resolution and prototype ILI eligibility |
| `backend/tests/test_surveillance_data.py` | Valid and deliberately broken fixtures -> schema/data assertions -> automated test results |
| `backend/data/surveillance/` | Generated source tables, manifest and derived report |
| `docs/surveillance/data-dictionary.md` | Every field, grain, identifier and missing-value rule |
| `docs/surveillance/sample-records.json` | Actual complete records selected from the generated data; traceable learning examples |

No new dependencies. Generation uses the Python standard library; schemas use existing
Pydantic, and tests use existing pytest. The extractor is not called or imported.

## Generate and verify

From the repository root, using the existing virtual environment:

```sh
cd backend
../.venv/bin/python -m scripts.generate_surveillance --write
../.venv/bin/python -m scripts.generate_surveillance --check
../.venv/bin/python -m pytest tests/test_surveillance_data.py -q
```

`--write` regenerates only the five declared files in `backend/data/surveillance/`.
`--check` is read-only: verify checksums, typed schemas, integrity, exact regenerated
bytes and the quality report. CLI failures are explicit and return a nonzero exit code.
Use `--seed 123 --output-dir /tmp/symptom-watch-learning --write` to explore a different
seed without changing the review dataset. Use the same seed/directory with `--check`.
The loader accepts a directory argument for tests and future dependency injection.

The seed is 20261206, visit coverage 2026-06-01 through 2026-11-30, and snapshot
2026-12-06T00:00:00+08:00. Output is deterministic in the supported project environment;
byte comparison tests detect serialization/runtime differences.

## Relationships

```mermaid
erDiagram
    SYNTHETIC_PATIENT_ID ||--o{ ENCOUNTER : identifies
    ENCOUNTER ||--o{ SYMPTOM_RECORD : records
    ENCOUNTER ||--o{ LAB_RESULT : orders
    LAB_RESULT ||--o{ LAB_REVISION : versions
```

Patient identity and logical lab result are conceptual entities, not extra tables.
Lab result revisions are stored together in `laboratory_results.json`.

`SYN-SW-P0001` attends `SYN-SW-E0001` and `SYN-SW-E0601` on the same visit date.
Both encounters can contain fever/cough, but the daily fever-patient count is one.
The first encounter directly creates lab orders using its own encounter and patient IDs.
`SYN-SW-R00001-V1` and `-V2` are two versions of the SAME COVID result, not two tests.
The later revision corrects a negative to a positive. Another order is a genuine repeat test.

Exact records and timestamps are in `sample-records.json`; use it alongside the dictionary.

## How generation works

`generate_dataset()` creates a local `random.Random(seed)`, never the wall clock or a
network request. The first 600 encounters establish 600 stable identities; the next 30
are guaranteed same-day repeat visits, and the remaining 270 reuse existing identities.
Structured symptom states are generated directly and remain the reference labels.
No extractor output is presented as ground truth.

Most symptom assessments have all seven observed states. Some are partial (unknown
states), and some are wholly missing (no symptom rows). Measurements and onset can be
unknown independently. Family/past/resolved statements deliberately test exclusion logic.
Lab orders are generated from the encounter object, with panel items, repeated specimens,
final/pending/cancelled statuses, reporting delays and preserved corrections.

Stable examples occupy the first encounters:

| Encounter | Purpose |
|---|---|
| E0001 | ILI met; COVID result corrected negative -> positive; separate repeat order |
| E0002 | Final negative panel |
| E0003 | Pending-only, uncollected panel |
| E0004 | No laboratory order |
| E0005 | Multiple positive pathogens |
| E0006 | Missing symptom assessment |
| E0007 | ILI not met: cough absent |
| E0008 | Insufficient ILI information: onset unknown |
| E0009 | ILI met at the inclusive 10-calendar-day boundary |
| E0010 | ILI not met at 11 calendar days |
| E0601 | Same patient/day as E0001; duplicate patient counts must collapse |

All abbreviated encounter names above have prefix `SYN-SW-`.

2026-07-12 and 2026-09-08 simulate missing feeds. 2026-08-15 and 2026-11-20 have
partial coverage. 2026-06-15 is a complete feed with genuinely zero visits. A chart must
distinguish the zero day from the missing days. Counts on partial days are incomplete.

## Counting contract for later phases

These are approved project definitions, not implemented HTTP aggregations in Phase 1.

- Daily symptoms: filter by encounter visit date in Asia/Taipei, then collect distinct
  patient IDs per symptom with `present/self/current` observations. Repeated visits on
  that date collapse. Total symptomatic patients is the UNION across tracked symptoms.
- Period totals: distinct patient IDs across qualifying encounters in the entire selected
  period; do not sum daily counts or overlapping symptoms.
- Daily positive patients: resolve available result revisions, select finalized positive
  results, group by specimen collection date and pathogen, then deduplicate patient IDs.
  Repeated specimens may count the same person on different dates. These are not newly
  acquired infections. Different positive pathogens can overlap in patients.
- Previous day: compare the same metric/filter with the preceding calendar day, even
  outside the visible range. Percentage change is null when the previous count is zero.
  Missing/partial coverage makes the comparison unavailable.
- Seven-day average: trailing seven calendar days, including the selected day, with
  six-day lookback before the visible start. Include true zeros; any missing/partial
  day makes the full-coverage average unavailable. Do not replace unknown with zero.
- Unknown symptom onset excludes that observation from an onset-date view; it does not
  change the visit date. Visit, onset, specimen, result and availability remain separate.
- Symptom share denominator: distinct patients with at least one COMPLETE symptom
  assessment that day; numerator must use that same complete-assessment cohort.
  Partial-assessment observations can contribute to count charts, but not this share.
- ILI share denominator: distinct patients whose daily ILI state is assessable. Assess
  each encounter independently (never combine fever from one visit with cough from another).
  Patient/day state: met if any encounter is met; otherwise insufficient if any encounter
  is insufficient; otherwise not met. Missing-coverage days are unavailable.
- Phase 1 quality profiles are descriptive counts of source rows and missingness; they
  must not be mistaken for production dashboard metrics or patient-level outcome proportions.

## WHO-based ILI operational rule

The reference definition describes an acute respiratory infection with measured fever
>=38 C and cough, with onset within the last 10 days. It is a surveillance syndrome,
not laboratory-confirmed influenza. [WHO influenza surveillance definitions](https://www.who.int/teams/global-influenza-programme/surveillance-and-monitoring/influenza)

`assess_ili(encounter, symptoms)` is a separate prototype rule, outside frozen v4:

1. ARI must be explicitly present in the structured encounter.
2. The encounter must have a measured temperature >=38 C.
3. Cough must be present, current and self in the same encounter.
4. Respiratory onset must satisfy `visit_date - 10 days <= onset_date <= visit_date`,
   using Asia/Taipei calendar dates. Exactly 10 is included; 11 is excluded. This calendar
   interpretation is explicit project operationalization, not a WHO timestamp specification.
5. A known failing criterion yields `not_met`. Otherwise a required unknown yields
   `insufficient_information`. All criteria satisfied yields `met`.

This does not infer a diagnosis, medical risk, hospitalization requirement or infection site.
The generator is illustrative, not calibrated to clinical prevalences or test accuracy.

## Practise the data concepts without changing existing practice files

From `backend/`, run the following in a Python REPL, or copy it into a NEW file of your
choice. Existing `practice*.py` files are untouched.

```python
from datetime import date
from zoneinfo import ZoneInfo
from services.surveillance_validation import load_dataset, current_self_symptom

data = load_dataset()
encounters = {row.encounter_id: row for row in data.encounters}
selected_day = date(2026, 6, 1)
fever_patients = set()
for symptom in data.symptoms:
    encounter = encounters[symptom.encounter_id]  # explicit foreign-key join
    visit_day = encounter.visited_at.astimezone(ZoneInfo("Asia/Taipei")).date()
    if visit_day == selected_day and symptom.symptom_id == "fever" and current_self_symptom(symptom):
        fever_patients.add(symptom.patient_id)
print(len(fever_patients))
```

Use another set for all qualifying symptom patients; union sets rather than adding counts.
For the same-day repeat fixture, filter encounters E0001/E0601: two fever rows represent
one patient. A missing-feed day needs a coverage check before displaying any count.

```python
from datetime import timedelta
from services.surveillance_validation import latest_results

history = [row for row in data.laboratory_results if row.result_id == "SYN-SW-R00001"]
before_correction = latest_results(data, history[1].available_at - timedelta(seconds=1))
at_correction = latest_results(data, history[1].available_at)
print(next(row.value for row in before_correction if row.result_id == "SYN-SW-R00001"))  # negative
print(next(row.value for row in at_correction if row.result_id == "SYN-SW-R00001"))      # positive
```

## API/frontend learning boundary

There is no surveillance route yet. Existing Swagger UI at `http://127.0.0.1:8000/docs`
will NOT list `/api/surveillance/*`. Phase 1 is tested by the generator/validator and pytest.
Do not test a future endpoint and assume a 404 is a data failure.

After Phase 1 approval, Phase 2 will use `Depends` to supply a repository/service, read
these typed files, resolve as-of revisions, aggregate unique patient sets, and return
Pydantic HTTP response schemas. Phase 3 will call those routes through the existing
`frontend/lib/api.js` helper. Neither flow has been added now.

## Deferred linked-cohort design (not implemented)

The approved experimental window is proposed as the half-open interval
`index_visited_at <= collected_at < index_visited_at + timedelta(days=7)`.
This is exactly 168 hours, not seven calendar-date labels. Only explicit encounter links
are allowed. An `as_of` result uses only revisions available by that instant, including
corrections then known. Testing and result delays remain separate from collection timing.

Before Phase 4, review:
- Whether later encounters require an explicit episode-link field rather than sharing a
  patient ID. Current lab links identify the order-origin encounter only.
- Full follow-up requires the window to have elapsed, verified encounter/lab coverage
  throughout it, and known panel status. The manifest currently measures visit coverage,
  not lab-feed completeness, so it cannot establish complete laboratory follow-up.
- Pending/indeterminate/partial panels remain unresolved; untested is not negative.
- A result-availability grace period must be separately specified if required; none is
  silently assumed in Phase 1. Recent cohorts must not be classified as completed negatives.

No Sankey, conversion rate, pathogen outcome proportion, validated co-infection analysis,
lead-lag estimate, anomaly detector or medical prediction is calculated.

## Review limits

Synthetic distributions are arbitrary and not representative. Future API rules must be
tested independently of these illustrative correlations. Per-symptom onsets are stored
separately but share the episode onset in this first generator; independent onset trajectories
could be added as a separately reviewed scenario. There are no symptom revision histories,
real identity resolution, staff status or external clinical data. The frozen extractor's
independent-validation status is not changed by any of these data-quality tests.
