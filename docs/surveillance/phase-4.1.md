# Phase 4.1 — Linked Symptom-to-Diagnosis Backend

Backend implementation for review. Phase 4.2 has not started. No frontend page, dependency, dataset, coverage metadata, practice file, frozen v4 rule or existing daily aggregation rule was edited by this implementation. No commit or push was performed.

## Definitions to review first

The [cohort and follow-up contract](phase-4.1-definitions.md) was written before implementation. Its key choices are:

- One earliest qualifying index encounter per patient **within the requested range**, using an explicit encounter/patient join. No patient-level association is inferred from daily totals, and no later encounter is borrowed into an episode.
- An experimental **168 elapsed-hour half-open collection window**: `[index visit, index visit + 168 hours)`. Start is included, end excluded. Touched collection dates require explicit complete feed audits known at the historical cutoff; a clock-closed window alone is insufficient.
- Latest logical-result revision available at `as_of`, including delayed reports about eligible specimens. Repeat specimens deduplicate by patient and target.
- Follow-up maturity means clock-closed, fully covered collection dates and usable linkage. It does not guarantee a complete finalized panel. Unknown follow-up and invalid linkage remain in cohort totals and Sankey flows.
- A single-target-only classification requires definitive evaluation of all three targets and no unresolved item. Multiple detections take precedence over incomplete remaining testing. A known positive with missing targets remains incomplete testing while contributing to its pathogen-specific observed-positive count.
- **Untested ascertainment is unavailable with the current source.** The collected-result manifest is not a complete order inventory. No visible eligible testing therefore produces unknown/unavailable, even with complete collected-result coverage. `untested` is represented with `count=null`, `observed_count=0` and null proportion, rather than inventing a confirmed no-testing group. Any future confirmed-untested rule needs a separately approved ascertainment source.

The definition document includes full precedence, specimen eligibility, revision handling, missing-linkage behavior, coverage requirements and all denominators.

## Endpoint and contract

`GET /api/surveillance/outcomes`

| Query parameter | Behavior |
| --- | --- |
| `selection` | Required: `fever`, `cough`, `sore_throat`, `runny_nose`, `headache`, `fatigue`, `shortness_of_breath`, `total_symptomatic`, or `ili` |
| `start_date`, `end_date` | Inclusive index visit dates in Asia/Taipei; omitted bounds use manifest limits |
| `visit_type` | Optional `outpatient`, `emergency`, or `inpatient` |
| `as_of` | Optional timezone-aware cutoff; defaults to snapshot, cannot exceed it |
| `follow_up_days` | Fixed experimental value `7`; other values rejected |

The response has `meta` and `data`. Metadata provides resolved filters, source snapshot, dataset/coverage/definition versions, request ID, warnings and metric definitions. Data includes:

- Total, mature/assessable, incomplete-follow-up and linkage-excluded cohort metrics, each with complete `count` and separate `observed_count`.
- Ten exclusive outcome buckets: the eight requested categories plus unknown/unavailable and linkage-excluded. Observed bucket counts conserve the full observed cohort. Complete cohort counts stay null if the index-feed scope is incomplete. The untested bucket remains explicitly unavailable.
- Target-specific positive patients, including applicable multiple-target detections and known positives whose overall follow-up is incomplete. These differ from the stricter exclusive "only" categories.
- Whole-observed-cohort fractions with explicit numerators and denominators, including unknown/excluded patients in the denominator.
- Separate `observed_finalized_patient_positivity` for each target. This denominator is distinct observed patients with an eligible definitive positive or negative for that target. It is not a lab-item denominator or the whole cohort. Zero denominators yield null.
- Independent coverage/quality diagnostics and Sankey-compatible nodes and links. Zero-count nodes remain explicit; future visualizations may omit them visually without changing accounting.

Invalid queries use the existing standardized 422 error envelope and `X-Request-ID`. Invalid/unavailable persisted source files use the existing 503 dataset error; malformed source relationships are not silently accepted. The service also defensively quarantines identifiable selected patients if an upstream adapter supplies a broken laboratory relationship after validation. Valid source data currently has zero such exclusions.

Example request:

```sh
curl --get 'http://127.0.0.1:8000/api/surveillance/outcomes' \
  --data-urlencode 'selection=total_symptomatic' \
  --data-urlencode 'start_date=2026-06-01' \
  --data-urlencode 'end_date=2026-06-01' \
  --data-urlencode 'follow_up_days=7'
```

This actual request returns 3 observed index patients and 3 mature/assessable follow-ups: one COVID-19-only classification, one pending-only classification and one unknown/unavailable classification. All three remain in outcome denominators. The full response, including every zero and unavailable category, appears in the [source reconciliation artifact](phase-4.1-reconciliation.json), case 2.

## Source-level reconciliation

Reproduce the independent scan with existing dependencies:

```sh
cd backend
../.venv/bin/python -m scripts.reconcile_surveillance_outcomes
```

The script reads raw JSON directly. It does not import the production cohort service or classification helpers. It independently chooses index encounters, resolves revisions, applies window and feed rules, partitions patients, calculates denominators and checks actual FastAPI TestClient responses. Nine requests cover the full period, narrower mature ranges, a historical correction, incomplete index coverage, unavailable follow-up, missing-feed empty evidence and a genuine zero day. Every case checks observed counts, complete-versus-null counts, fractions and Sankey conservation.

For the full `total_symptomatic` range, the actual API reports:

| Quantity | Observed patients |
| --- | ---: |
| Total cohort | 529 |
| Mature / assessable follow-up | 192 |
| Incomplete follow-up | 337 |
| Linkage excluded | 0 |
| COVID-19 only | 12 |
| Influenza A only | 12 |
| Influenza B only | 12 |
| Multiple pathogens detected | 15 |
| Negative for all three | 43 |
| Incomplete/indeterminate testing | 38 |
| Pending only | 13 |
| Unknown/unavailable | 384 |

The outcome counts sum to 529. Unknown includes both incomplete follow-up and assessable windows without eligible visible testing. Confirmed untested remains unavailable. The full index range contains deliberately incomplete symptom-feed dates, so complete cohort `count` fields are null; these are observed-cohort figures, not complete hospital totals.

Pathogen-specific observed positive patients are **COVID-19 65, influenza A 66 and influenza B 61**. Their observed finalized-tested denominators are **268, 267 and 274**, respectively. For example, COVID-19's observed whole-cohort positive proportion is `65/529`, whereas observed finalized-patient positivity is `65/268`. Neither is the COVID-19-only whole-cohort classification proportion `12/529`, and none is an individual probability or a validated symptom-to-infection conversion estimate.

Eight source examples cover every outcome group observable in the original records:

| Outcome | Synthetic patient | Explicit index encounter | Representative revision evidence |
| --- | --- | --- | --- |
| COVID-19 only | `SYN-SW-P0001` | `SYN-SW-E0001` | `SYN-SW-R00001-V2`; other targets and repeat specimens are retained in the artifact |
| Influenza A only | `SYN-SW-P0296` | `SYN-SW-E0296` | `SYN-SW-R00562-V1` through `SYN-SW-R00564-V1` |
| Influenza B only | `SYN-SW-P0183` | `SYN-SW-E0183` | `SYN-SW-R00354-V1` through `SYN-SW-R00356-V1` |
| Multiple targets | `SYN-SW-P0549` | `SYN-SW-E0549` | `SYN-SW-R01045-V1` through `SYN-SW-R01047-V1`; COVID-19 and influenza B detected |
| All three negative | `SYN-SW-P0002` | `SYN-SW-E0002` | `SYN-SW-R00007-V1` through `SYN-SW-R00009-V1` |
| Incomplete testing | `SYN-SW-P0136` | `SYN-SW-E0136` | `SYN-SW-R00267-V1` |
| Pending only | `SYN-SW-P0566` | `SYN-SW-E0566` | `SYN-SW-R01074-V1` |
| Unknown/unavailable | `SYN-SW-P0137` | `SYN-SW-E0137` | No visible eligible linked testing; not relabelled untested |

The artifact retains qualifying symptom record IDs, exact index visits, follow-up ends, all linked result revisions, visibility/selected-revision flags and the collection-date coverage events used. Missing linkage is absent from valid persisted data and is exercised through deliberately broken in-memory adapter tests instead of modifying source records.

Historical example: for the June 1 inpatient fever cohort, cutoff `2026-06-05T06:32:59+08:00` retains the negative version of logical result `SYN-SW-R00001`; at `2026-06-05T06:33:00+08:00`, its positive correction becomes visible. COVID-19 observed positives change from 0 to 1. Follow-up is still incomplete at both cutoffs, so the exclusive outcome remains unknown/unavailable and the complete positive count remains null.

## Learning guide using actual files

A cohort is a defined group followed from a common starting rule. Here the group is patients with a documented qualifying symptom or syndrome at a selected index encounter. The grouping is relational, not an inference from two daily trend lines rising together.

```mermaid
flowchart TD
    A[GET query: selection, dates, visit type, as_of] --> B[router outcomes]
    B --> C[get_surveillance_outcomes_service]
    C --> D[Shared validated SurveillanceRepository]
    B --> E[SurveillanceOutcomesService.outcomes]
    E --> F[resolve_query and select_indices]
    F --> G[inspect: explicit links, revisions, window and coverage]
    G --> H[classify_testing]
    H --> I[Patient partitions, positive sets and denominators]
    I --> J[Conservation checks and typed OutcomesResponse]
    J --> K[JSON counts, warnings and Sankey nodes/links]
```

1. **HTTP query parsing:** `backend/schemas/surveillance_outcomes.py` defines `OutcomesQuery`. FastAPI's `Query()` in `backend/routers/surveillance.py::outcomes` converts URL dates and timestamps into typed values and rejects unsupported selections or follow-up durations. `selection` must be supplied explicitly.
2. **Dependency injection:** `backend/dependencies.py::get_surveillance_outcomes_service` receives the existing surveillance service through `Depends`, reusing its lazy validated repository. This adds a separate cohort service while leaving `SurveillanceService.aggregate` and the daily endpoints unchanged.
3. **Loading and foreign-key validation:** `SurveillanceRepository.load` reads the original tables and existing supplemental coverage through their established validators. `encounters_by_id`, `symptoms_by_encounter` and `results_as_of` supply explicit joins and historical result resolution. Nothing is written back.
4. **Choosing the index:** `SurveillanceOutcomesService.resolve_query` reuses the existing public date/as_of validator. `select_indices` sorts encounters by visit timestamp and ID, tests visible qualifying symptom records, and stores the first qualifying encounter in a dictionary keyed by patient ID. A repeated patient cannot add a second cohort member. For ILI, it reuses `assess_ili` and hides a temperature not yet measured at the historical cutoff.
5. **Joining laboratory records:** `inspect` calls `repository.results_as_of`, then builds dictionaries of latest results by encounter and patient. The encounter index retrieves candidate linked evidence. Both IDs must match. The patient index is used only to detect malformed links and count ignored legitimate other-encounter records; it never merges episodes.
6. **Window and coverage:** `inspect` computes the UTC half-open interval. A collected result qualifies by specimen time; an uncollected order placed within the interval remains unresolved context. `collection_coverage` lists every calendar day touched and uses the existing `coverage_as_of`. The stage records whether follow-up is assessable, incomplete or linkage-excluded.
7. **Classifying and deduplicating:** `classify_testing` builds Python sets of positive targets and definitively evaluated targets. Repeated positive specimens cannot multiply a patient's target count. The class applies the documented precedence; latest revisions have already replaced older versions before this step. A correction can therefore retract an earlier positive.
8. **Numerators and denominators:** `outcomes` uses `Counter` for exclusive partitions, and sums one Boolean membership per patient for each target's positive and tested sets. `fraction` returns the explicit numerator, denominator and null-safe ratio. It never divides by a silently reduced mature-only cohort for whole-cohort proportions.
9. **Sankey response:** `outcomes` creates string-ID nodes for the root cohort, three follow-up stages and exclusive outcomes. Each patient contributes exactly one unit through one stage and one outcome. It checks node inflow/outflow before emitting `CohortSankey`; FastAPI serializes `OutcomesResponse` to JSON. This phase supplies data only; no frontend diagram is added.
10. **Practise independently:** Begin with the June 1 total-symptomatic request above, then compare the two historical cutoffs in the example. Request June 15 to see a genuine empty cohort, July 12 to see empty observed evidence under missing index coverage, and November 30 to see follow-up crossing the coverage boundary. Compare `count` and `observed_count` rather than converting nulls to zeros. Run the reconciliation script and trace the synthetic IDs back to the original JSON files. Do experiments in separate scratch code; frozen extractor rules and source records do not need editing.

## Swagger UI

Start the existing application from `backend/` with the existing virtual environment:

```sh
../.venv/bin/python -m uvicorn main:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs`. Under **surveillance**, expand **GET /api/surveillance/outcomes**, choose **Try it out**, set `selection` to `total_symptomatic`, `start_date` and `end_date` to `2026-06-01`, leave `as_of` blank for the source snapshot, and execute. Inspect the resolved filters, all outcome buckets, distinct denominator IDs, warnings, and Sankey links. Then set `as_of` to each historical timestamp above. Swagger performs the same GET query validation as any other client. The OpenAPI schema and required selection parameter are regression-tested; no browser visualization is part of this phase.

## Verification and limitations

Run `../.venv/bin/python -m pytest -q` from `backend/`. The suite covers unique patients, repeat/nonqualifying encounters, timestamp ties, selection and visit filters, symptom status/experiencer/temporality, historical observations and temperature, collection boundaries in local time and UTC, delayed reports, corrections and retractions, multiple targets, incomplete panels, pending orders, no-testing evidence, missing metadata, partial/missing/unknown coverage, follow-up beyond the manifest, linkage quarantine, empty denominators, API validation/request IDs and cohort/Sankey conservation.

The original Phase 2 test that enumerated exactly three surveillance routes now includes the approved fourth endpoint; its checks of the existing query contract and read-only methods remain. Final results: **385 backend tests passed**, including **50 new cohort tests**. The one warning is the existing dependency OpenTelemetry deprecation. Nine independent source/API reconciliations passed, including eight outcome-specific source examples. Exact source regeneration and supplemental coverage regeneration checks passed. Frozen v4 rule/development-data hashes match their existing frozen manifest. All 103 read-only reference hashes remained unchanged during final verification. `git diff --check` passed. No frontend test/build rerun was required because this phase made no frontend changes.

Source and supplemental generators are checked with `--check`, never `--write`. Frozen v4 source/development-data hashes are checked against the existing blind-v2 manifest. [Verification reference hashes](phase-4.1-preservation.json) cover frontend/source/research/practice files during final verification. Practice files may contain the user's own edits; this work does not overwrite or revert them.

Limitations remain explicit: synthetic arbitrary distributions; no independent clinical validation; no complete laboratory order inventory; no symptom ingestion/revision history; no inferred episode relationships; conservative all-touched-day collection coverage; fixed dataset timezone; no causal attribution, first-infection incidence, individual infection probability or clinical prediction. The observed finalized-tested subset can be selected and incomplete, so its positivity must not be interpreted as a population estimate. No confirmed untested counts can be provided until appropriate ascertainment data is approved.

## Modified files in Phase 4.1

| File | Responsibility |
| --- | --- |
| `backend/schemas/surveillance_outcomes.py` | Separate typed query, response, fraction, quality and Sankey contracts |
| `backend/services/surveillance_outcomes_service.py` | Index selection, explicit joins, follow-up, classification, metrics and conservation |
| `backend/dependencies.py` | Cohort service injection using the existing repository |
| `backend/routers/surveillance.py` | Add the read-only outcomes endpoint |
| `backend/tests/test_surveillance_outcomes.py` | New hand-counted cohort and temporal/API regression tests |
| `backend/tests/test_surveillance_api.py` | Extend the authorized route-scope assertion to four endpoints |
| `backend/scripts/reconcile_surveillance_outcomes.py` | Independent raw-source/API verification and synthetic row-level examples |
| `backend/README.md` | Current endpoint and review-guide links |
| `docs/surveillance/phase-4.1-definitions.md` | Rules documented before implementation |
| `docs/surveillance/phase-4.1.md` | This review and learning guide |
| `docs/surveillance/phase-4.1-reconciliation.json` | Nine actual API responses and independent source evidence |
| `docs/surveillance/phase-4.1-preservation.json` | Read-only verification reference hashes |

Earlier uncommitted work and user edits remain present in the workspace; the full `git status` is not a list of changes made in this phase. Stop here for review of definitions, source reconciliation and API responses before any Phase 4.2 frontend implementation.
