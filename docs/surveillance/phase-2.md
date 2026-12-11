# Symptom Watch — Phase 2 backend API and learning guide

Phase 2 implements three read-only endpoints. No frontend page/navigation, database,
new dependency, extractor change, cohort conversion metric or Sankey was added.
Source data remains the separate, unchanged Phase 1 synthetic population in Asia/Taipei.

## File list

| Path | Change / responsibility |
|---|---|
| `backend/routers/surveillance.py` | New GET routes and response contracts |
| `backend/schemas/surveillance.py` | Extended after Phase 1 definitions with query/response schemas; original record definitions retained |
| `backend/services/surveillance_service.py` | Shared `aggregate()` pipeline and summary/trends/distribution projections |
| `backend/repositories/surveillance_repository.py` | Read, validate and index source files; no counting or HTTP logic |
| `backend/dependencies.py` | Cached `get_surveillance_service()` dependency, explicit 503 on invalid source data |
| `backend/main.py` | Register the new router only |
| `backend/errors.py` | Opt surveillance validation errors into the existing standard error envelope |
| `backend/practice4.py` | New standalone learning example; existing practice files untouched |
| `backend/tests/test_surveillance_api.py` | 46 new service/API/reconciliation tests |
| `backend/scripts/reconcile_surveillance.py` | Independent JSON source scans and actual API example generation |
| `docs/surveillance/phase-2-examples.json` | Complete actual request/response examples for all three routes |
| `docs/surveillance/phase-2-reconciliation.json` | Source patient/encounter/revision evidence for six review cases |
| `docs/surveillance/phase-2.md` | This endpoint contract and learning guide |
| `docs/surveillance/README.md`, `backend/README.md` | Links to the current Phase 2 guide |

The existing Phase 1 JSON files, generator and validation functions were not modified.
The new module imports their loader, validator, current-symptom predicate, ILI function
and result-revision resolver. No surveillance result is based on a Detective request.

## Data flow

```mermaid
flowchart TD
    Q[GET query parameters] --> R[routers/surveillance.py]
    R --> P[SurveillanceQuery: parse and validate types]
    D[dependencies.py: cached service] --> R
    F[Unchanged Phase 1 JSON files] --> L[load_dataset: checksums and Pydantic source validation]
    L --> V[SurveillanceRepository: integrity checks and explicit-key indexes]
    V --> A[SurveillanceService.aggregate]
    P --> A
    A --> S[Daily patient sets and coverage]
    S --> O[summary / trends / symptoms projections]
    O --> M[Typed response model]
    M --> J[FastAPI JSON response + X-Request-ID]
```

## Query contract — shared by all three routes

| Parameter | Default | Validation / meaning |
|---|---|---|
| `start_date` | `2026-06-01` from manifest | ISO date; inclusive; inside manifest visit coverage |
| `end_date` | `2026-11-30` from manifest | ISO date; inclusive; start <= end |
| `selected_date` | Resolved `end_date` | Must lie inside the selected range; snapshot/distribution date |
| `visit_type` | Omitted = all | `outpatient`, `emergency`, `inpatient`; lab records use their explicitly linked encounter setting |
| `symptom` | Omitted = all 7 | Repeat for multiple series, e.g. `symptom=fever&symptom=cough`; unknown/empty IDs rejected; duplicates collapse into catalog order |
| `as_of` | `2026-12-06T00:00:00+08:00` from manifest | Timezone-aware ISO datetime; from coverage start midnight through snapshot, inclusive |
| `rolling_window` | `1` | Exactly `1` or `7`; only `/trends` returns averages |

All dates use Asia/Taipei, regardless of the offset used to express `as_of`. A value in
UTC is converted as an instant, not reinterpreted as a local time. Raw URL `+` characters
must be percent encoded; use `curl --data-urlencode` for offset timestamps.

Other query parameters are rejected. Invalid types, dates, enum values, reversed ranges,
out-of-range selected dates and unsupported snapshots return 422 using the standard
`{"error": {"code", "message", "stage", "request_id", "fields"}}` envelope. Type errors
have field details; cross-field/dataset-boundary errors have a descriptive message.

The range can extend after a historical `as_of`: later days return future/incomplete
coverage and `count: null`, not future observations. The current historical day is partial
until its next midnight. Query dates outside the visit manifest are rejected, although
previous-day and rolling lookbacks may cross its start and then become unavailable.

## GET /api/surveillance/summary

Returns:
- `meta`: actual resolved filters, request ID, source snapshot, timezone, metric definitions,
  synthetic population note and explicit coverage/history limitations.
- `data.snapshot`: selected day, metric values, previous-day comparisons and assessment/feed quality.
- `data.period_unique_patients`: one patient set across the entire requested range for each metric.
- `data.laboratory_context`: latest visible pending/cancelled/indeterminate/uncollected result-item
  counts for encounters visited in the requested range, plus encounters without visible orders.

```sh
curl -G http://127.0.0.1:8000/api/surveillance/summary \
  --data-urlencode start_date=2026-06-01 \
  --data-urlencode end_date=2026-06-02 \
  --data-urlencode selected_date=2026-06-01
```

Actual metric fragment from this request:

```json
{
  "metric_id": "fever",
  "count": 2,
  "observed_count": 2,
  "coverage": "complete",
  "previous_day": {
    "date": "2026-05-31",
    "count": null,
    "observed_count": 0,
    "status": "unavailable",
    "delta": null,
    "percent_change": null
  }
}
```

No verified coverage exists for May 31, so its lack of rows is not a valid zero baseline.
Full responses are in `phase-2-examples.json` (generated by real in-process requests).

## GET /api/surveillance/trends

Returns inclusive daily `points`, each with metrics, symptom-feed and lab-feed coverage,
and an empty `rolling_averages` list for window 1. Window 7 returns an average per metric
with `complete_days`. Both symptom and laboratory series share these daily points, but
their metadata declares different date bases.

```sh
curl -G http://127.0.0.1:8000/api/surveillance/trends \
  --data-urlencode start_date=2026-06-15 \
  --data-urlencode end_date=2026-06-15 \
  --data-urlencode symptom=fever \
  --data-urlencode symptom=cough \
  --data-urlencode rolling_window=7
```

The actual fever average on June 15 is `1.1428571428571428` with `complete_days: 7`.
The daily fever count is zero. The average includes June 9–15, despite the visible range
being one day; it does not average only dates shown on screen. Laboratory averages are
null because their independent feed completeness is unknown.

## GET /api/surveillance/symptoms

Returns `selected_date`, selected symptom `distribution`, `total_symptomatic`, `ili`, and
the same `quality` values used by summary. Distribution items include previous-day
comparisons. This endpoint supplies the future horizontal bar chart; no chart is added now.

```sh
curl -G http://127.0.0.1:8000/api/surveillance/symptoms \
  --data-urlencode start_date=2026-06-01 \
  --data-urlencode end_date=2026-06-01 \
  --data-urlencode symptom=fever \
  --data-urlencode symptom=cough
```

Symptom selection controls returned symptom series, not the meaning of total symptomatic
patients or ILI. Those always evaluate all seven symptoms / all required ILI criteria.

## Counting and completeness

`aggregate()` constructs sets indexed by `(reporting_date, metric_id)`. A qualifying
symptom adds a patient ID both to its symptom set and the all-symptoms union. A repeated
visit or multiple mentions does not increase that patient's set membership.

For ILI, the existing Phase 1 `assess_ili()` is evaluated within each encounter. The
patient/day is met if any single encounter meets all criteria; otherwise insufficient
information takes precedence over not met. Its insufficient-patient count is in `quality`.
The approved 0–10-calendar-day boundary is retained. These are syndrome counts, not
confirmed influenza counts, and no frozen medical or NLP rule was changed.

Positive laboratory patients use `results_as_of()` -> existing `latest_results()`:
1. Keep only result revisions with `available_at <= as_of`.
2. Select the highest known revision per logical result ID.
3. Keep finalized/corrected positive results with a collected specimen.
4. Join the original encounter for visit-type filtering, even when that encounter's visit
   date precedes the requested collection-date range.
5. Group by local collection date and pathogen; insert patient IDs into sets.

A corrected negative replaces an earlier positive; a corrected positive replaces an
earlier negative. A later repeat specimen is still a separate logical test but cannot
double-count one patient/pathogen/day. Different pathogens may count the same patient.
Positive specimens are not interpreted as newly acquired infections.

Every metric returns:
- `count`: complete-feed documented patient count, or null if feed coverage is incomplete.
- `observed_count`: deduplicated available evidence, even on partial/unknown days.
- `coverage`: complete, partial, missing, unknown, outside_period or future.

Complete symptom feed does not mean every patient's symptom assessment is complete.
Counts describe documented present symptoms; they do not impute unknown symptoms.
`quality` reports observed encounters/patients, patients with complete/incomplete assessments
and insufficient ILI information. Complete/incomplete groups can overlap across visits.

All returned metrics are **counts**, so definition denominators are null. No testing
positivity percentage, outcome proportion or conversion denominator is introduced.

### Independent lab-feed coverage

The accepted Phase 1 manifest has visit/symptom coverage only. There is no lab-feed
completeness calendar or result-finalization watermark. The repository therefore verifies
that evidence is absent rather than inventing complete laboratory coverage.

For dates within the dataset that have started, laboratory `coverage` is `unknown`,
`count` is null, and `observed_count` provides positive-patient evidence. No lab comparison
or seven-day average is claimed complete. On future dates the status is `future`.

This remains true even on a complete symptom day, a true zero-visit day, or a symptom-feed
outage: a different feed could still supply delayed specimens/results. Establishing lab
completeness would require a separately approved coverage contract; source files are unchanged.

`laboratory_context` is explicitly in logical result items, not patients. Its date basis
is the order-origin encounter visit, because uncollected pending orders have no specimen
date. No visible order is not the same as a negative result or proof of never being tested.

### Comparison and rolling rules

Previous-day absolute delta is current minus previous. Percent change is delta divided
by the previous count times 100. If either count is null, all changes are unavailable.
If the prior count is zero, the absolute delta is retained, percent is null and status is
`zero_baseline` (including 0 -> 0). The prior calendar day is retrieved outside the visible
range when needed. A lookback outside manifest coverage is unavailable, not zero-filled.

A seven-day average is the sum of seven daily complete counts divided by seven. It is
not a seven-day unique patient count. True zeros are included; any incomplete/unknown
day yields null. `complete_days` exposes how many of the seven are usable. Full-period
unique patients are computed with set union across days, not by adding daily counts.

## Historical limitations

Lab revisions have real synthetic availability times, so exact historical revision
selection is supported and tested, including equal-time boundaries and equivalent UTC
offsets. No future lab value is used.

Symptoms have observation times but no availability/revision history. We hide observations
not yet made and temperatures not yet measured, but cannot claim a verified historical
ingestion snapshot. ARI and respiratory onset belong to the encounter record and have no
separate change history. These limitations are returned in `meta.warnings` on every endpoint.

## Source reconciliation examples

Full source patient IDs, encounter IDs, symptom rows, lab revisions and API values are
in `phase-2-reconciliation.json`. The script independently scans JSON rather than calling
the service's aggregation or latest-result helper to derive expected patient sets.

| Date / filter | Source observations | Expected / actual API |
|---|---|---|
| June 1, all visits | Fever rows: E0001/P0001, E0137/P0137, E0601/P0001 | Fever count 2; three rows deduplicate to two patients |
| June 1, all visits | Symptomatic P0001, P0137, P0566 | Total symptomatic count 3, not summed symptom counts |
| June 15 | No encounter rows; coverage complete | Symptom count 0 |
| July 12 | No encounter rows; feed missing | Symptom count null, observed_count 0 |
| August 15 | E0423/P0423 and E0544/P0544 symptomatic; feed partial | Total symptomatic count null, observed_count 2 |
| June 1 specimens, inpatient, as_of June 5 06:32:59 +08:00 | R00001-V1 negative; V2 positive not available yet | COVID observed_count 0 |
| Same collection day/filter, as_of June 5 06:33:00 +08:00 | R00001-V2 now available; patient P0001 | COVID observed_count 1; complete count still null |

IDs above omit the `SYN-SW-` prefix only for readability. R00001 refers to `SYN-SW-R00001`.
Its collection was June 1 10:33 +08:00; v1 became available June 4 06:33; v2 became
available June 5 06:33. Its counted collection date stays June 1 after correction.

## Learning walkthrough

`SurveillanceRepository.load()` calls Phase 1 `load_dataset()` to read the files and verify
SHA-256 digests. The repository constructor calls `validate_dataset()` and builds
`encounters_by_id` and `symptoms_by_encounter`. Source errors return 503 through the cached
dependency; failed loads are not cached. Existing endpoints do not depend on this data.

The service joins by the supplied encounter ID, never by an approximate patient/date match:

```python
encounter = repository.encounters_by_id[result.encounter_id]
patient_ids = set()
patient_ids.add(encounter.patient_id)
patient_ids.add(encounter.patient_id)
assert len(patient_ids) == 1
```

`SurveillanceService.resolve_query()` supplies dataset-based defaults and checks date
relationships. `aggregate()` uses `visited_at.astimezone(self.zone).date()` for symptoms,
and `collected_at.astimezone(self.zone).date()` for positive specimens. `summary()`,
`trends()` and `symptoms()` project the same patient sets into different typed responses.

The router receives parsed query parameters with:

```python
query: Annotated[SurveillanceQuery, Query()]
service: SurveillanceService = Depends(get_surveillance_service)
```

It passes `request.state.request_id` to the service. The returned `SummaryResponse`,
`TrendsResponse` or `SymptomsResponse` is validated/serialized by FastAPI through the
declared `response_model`. Dates/timestamps become ISO JSON strings and null stays null.

`get_surveillance_service()` caches validated source data once per process. This avoids
reloading 3.6 MB for every request. Restart the backend after an approved dataset change;
no auto-refresh or write endpoint is provided. Tests can override the dependency or pass
an isolated validated dataset to `SurveillanceRepository`.

## Swagger UI practice

From the repository root:

```sh
source .venv/bin/activate
cd backend
uvicorn main:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs`:
1. Expand the **surveillance** tag.
2. Open `/summary`, click **Try it out**, enter June 1–2 and selected June 1; execute.
   Find fever 2 and total symptomatic 3 in `data.snapshot.metrics`.
3. Open `/trends`, choose June 15–15, add fever/cough to the symptom list, and set
   rolling_window to 7. Check fever daily 0 versus its seven-day average 8/7.
4. Open `/symptoms` for June 1 and compare its distribution with `/summary`.
5. Try July 12 to see missing coverage; compare with June 15's genuine zero.
6. For historical revisions, use `/summary` with June 1–1, visit_type inpatient, and the
   two June 5 cutoff instants in the reconciliation table. Observe COVID observed_count change.
7. Enter an invalid range or omit the timezone from `as_of` to inspect standard 422 errors.

OpenAPI parameter/response schemas were verified by automated requests. No browser/UI
interaction was claimed as tested, and no frontend calls have been added in Phase 2.

## Standalone Python practice

Run the new `backend/practice4.py` from `backend/`:

```sh
../.venv/bin/python practice4.py --date 2026-06-01
../.venv/bin/python practice4.py --date 2026-07-12
../.venv/bin/python practice4.py --date 2026-06-01 --visit-type inpatient
```

`fever_example()` reads the existing synthetic files via `load_dataset()`, builds an
encounter lookup, joins symptom records, checks date/setting and current-self-present
status, then inserts patient IDs into a set. It returns exact patient/encounter IDs so
you can inspect duplicate removal. For June 1 the count is 2 and encounter IDs are
E0001, E0137 and E0601. For July 12 the count is null, not a fabricated zero.

Change only the selected date or try adapting the loop to cough in a new practice file.
Do not add fever and cough set sizes for total patients; union their sets instead.

## Verification and reproduction

```sh
# backend/
../.venv/bin/python -m pytest tests/test_surveillance_api.py -q
../.venv/bin/python -m pytest -q
../.venv/bin/python -m scripts.generate_surveillance --check
../.venv/bin/python -m scripts.reconcile_surveillance --output-dir ../docs/surveillance
# frontend/
npm test
```

Executed results: 46 new API/service tests passed; the full backend suite passed 327
tests; existing frontend tests passed 31 tests. Six source reconciliations matched actual
API evidence. The accepted Phase 1 generator comparison/checksums passed unchanged.
Seven frozen v4 rule-file hashes still match their manifest, and 24 protected baseline
files (source data, fixtures, frozen rules and existing practice files) remained byte-identical.
Backend tests still emit the existing OpenTelemetry deprecation warning; no dependency
or telemetry setting was changed to suppress it.

Phase 3 remains pending user review. Do not interpret these synthetic observations as
population prevalence, incidence, validated forecasts, clinical diagnoses or outcome conversion.
