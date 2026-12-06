# Symptom Watch data dictionary — v1

Synthetic data only. Schema: `backend/schemas/surveillance.py`. The reporting timezone is
`Asia/Taipei`. All timestamps are timezone-aware ISO 8601 values. Dates are local calendar
dates, not UTC midnight timestamps. No records are linked to Virus Tracker or Detective.

## Files, grains and keys

| File under `backend/data/surveillance/` | Grain | Primary key |
|---|---|---|
| `encounters.json` | One visit/encounter, not one patient | `encounter_id` |
| `symptoms.json` | One canonical symptom observation for an encounter | `symptom_record_id`; also unique `(encounter_id, symptom_id)` |
| `laboratory_results.json` | One version of one pathogen result item | `result_record_id`; also unique `(result_id, revision)` |
| `manifest.json` | One versioned dataset description | `dataset_id` |
| `quality_report.json` | Derived validation report, not a fourth clinical source | `dataset_id` |

`patient_id` is a stable fictional identity across visits, not a per-row ID. There is no
patient demographic table in Phase 1. All 600 patient IDs originate in encounters.
`encounter_id` and `patient_id` in child records must agree with the encounter, and this
is validated. Lab linkage is assigned when generating the encounter; it is never guessed
from dates. No personal names, free-text clinical histories or real identities are stored.

## Patient encounters

| Field | Type / allowed values | Meaning and missing-value rule |
|---|---|---|
| `encounter_id` | `SYN-SW-E` + 4 digits | Unique encounter, including repeat visits |
| `patient_id` | `SYN-SW-P` + 4 digits | Stable identity from this dataset only |
| `visited_at` | Aware datetime | Actual synthetic attendance time; default symptom counting basis |
| `visit_type` | `outpatient`, `emergency`, `inpatient` | Fictional setting; does not establish hospital acquisition |
| `facility_id` | `SYN-SW-HOSPITAL` | Fictional facility |
| `department_id` | `medicine`, `emergency`, `respiratory` | Fictional department; independent of setting |
| `assessment_status` | `complete`, `partial`, `missing` | Complete: all 7 symptom states documented, no unknowns. Partial: all 7 fields represented, at least one unknown. Missing: no symptom rows and no measured/ARI/onset assessment |
| `measured_temp_c` | Number 30–45, or null | Structured measurement; null is not normal temperature |
| `temperature_measured_at` | Aware datetime or null | Present if and only if temperature exists; separate from symptom observation |
| `acute_respiratory_illness` | `present`, `absent`, `unknown` | Explicit synthetic assessment, not inferred by the extractor |
| `respiratory_onset_date` | Date or null | Encounter-level respiratory episode onset used for ILI; not a substitute for individual symptom onset |

Assessment completeness describes symptom fields, not ILI eligibility. A complete symptom
assessment can still have no measured temperature or onset date.

## Symptom records

| Field | Type / allowed values | Meaning and missing-value rule |
|---|---|---|
| `symptom_record_id` | `SYN-SW-S` + 5 digits | Unique observation |
| `encounter_id` | Encounter FK | Visit where the observation was recorded |
| `patient_id` | Patient identity | Must match the linked encounter |
| `symptom_id` | `fever`, `cough`, `sore_throat`, `runny_nose`, `headache`, `fatigue`, `shortness_of_breath` | Seven tracked symptoms; not an exhaustive medical symptom list |
| `status` | `present`, `absent`, `uncertain`, `unknown` | Unknown means not established, not absent |
| `experiencer` | `self`, `family`, `other` | Whose symptom was described |
| `temporality` | `current`, `past`, `resolved` | Whether it qualifies as current |
| `observed_at` | Aware datetime | Documentation time, distinct from visit and onset |
| `onset_date` | Date or null | Day of onset for a present symptom; may predate the dataset |
| `onset_precision` | `day`, `unknown` | `unknown` iff onset is null |
| `source_type` | `structured_synthetic` | Reference labels generated directly; not NLP predictions |

Count a current symptom only when status is present, experiencer self and temporality
current. Past/resolved/other-person findings remain in source data for exclusion tests.
No observation is fabricated for a missing assessment. Canonical duplicates are rejected;
symptom-record correction history is not implemented in Phase 1.

## Laboratory results

| Field | Type / allowed values | Meaning and missing-value rule |
|---|---|---|
| `result_record_id` | `<result_id>-V<revision>` | Unique immutable revision row |
| `result_id` | `SYN-SW-R` + 5 digits | Logical pathogen result across revisions |
| `revision` | Integer >=1 | Consecutive version number, not a repeat test |
| `supersedes_revision` | Integer or null | Null for v1; otherwise previous revision number |
| `encounter_id` | Encounter FK | Explicit order-origin encounter, even if collection occurs later |
| `patient_id` | Patient identity | Must match the encounter |
| `order_id` | `SYN-SW-O` + 4 digits | One order can have multiple pathogen result items |
| `specimen_id` | `SYN-SW-SP` + 4 digits or null | Required with collection time; uncollected orders have neither |
| `pathogen_id` | `COVID19`, `FLU_A`, `FLU_B` | Panel items are distinct; no unsupported RSV outcomes |
| `method` | `pcr`, `rapid_antigen` | Illustrative test method, no sensitivity/specificity assumptions |
| `status` | `pending`, `final`, `corrected`, `cancelled` | Lifecycle status; distinct from value |
| `value` | `positive`, `negative`, `indeterminate`, null | Null for pending/cancelled; never silently converted to negative |
| `ordered_at` | Aware datetime | Order creation time |
| `collected_at` | Aware datetime or null | Actual specimen collection time; basis for future positive-patient chart |
| `resulted_at` | Aware datetime or null | Final/corrected result time; null for pending/cancelled |
| `available_at` | Aware datetime | Time that this revision entered the dataset; used for `as_of` visibility |

Known timestamps follow `ordered_at <= collected_at <= resulted_at <= available_at`.
Lab orders cannot precede the linked visit. Every availability timestamp is at or before
the manifest snapshot. Pending/cancelled rows may lack collection; finalized rows cannot.
The default generator's pending-only orders are deliberately uncollected.

Valid revision transitions are pending -> final/cancelled, final -> corrected, and
corrected -> corrected. Collection may be added when an uncollected pending result
becomes final, but a known specimen identity cannot change. Revisions retain immutable
patient, encounter, order, pathogen, method and order time. Repeat tests use a new order,
specimen and result ID. A cancelled order remains distinct from an untested encounter.

`latest_results(dataset, as_of)` selects the highest revision whose `available_at <= as_of`.
This includes an exact availability boundary, excludes future revisions, requires an aware
timestamp, and rejects an `as_of` beyond the known dataset snapshot.

## Manifest

| Field | Meaning |
|---|---|
| `dataset_id` | `germ-lab-symptom-watch-synthetic-v1`; a separate fictional population |
| `schema_version` | `1.0`; source contract version |
| `metric_version` | `surveillance-demo-v1`; documented counting interpretation |
| `synthetic` | Always true |
| `seed` | Fixed local pseudo-random seed, default 20261206 |
| `reporting_timezone` | `Asia/Taipei` |
| `period_start`, `period_end` | Inclusive visit coverage: 2026-06-01 through 2026-11-30 |
| `snapshot_at` | Fixed 2026-12-06T00:00:00+08:00; includes delayed results after the visit period |
| `patient_count`, `encounter_count` | Expected source population size: 600 / 900 |
| `generator` | `scripts.generate_surveillance` |
| `population_note` | Separation from Virus Tracker, real people and Detective requests |
| `symptom_ids`, `pathogen_ids` | Allowed catalogs; checked against schemas |
| `coverage` | One row per calendar day with `date`, `status` and English `note` |
| `coverage[].status` | `complete`, `partial`, `missing`; coverage is about visit/symptom feed, not a pathogen result |
| `files` | Exact file names -> `{rows, sha256}` for the 3 source tables |
| `ili_definition` | WHO-based prototype eligibility and explicit calendar boundary |
| `future_follow_up` | Deferred experimental 7-day design; no conversion calculations |

The manifest has no volatile generation timestamp, so equal seeds produce equal bytes.
The quality report is derived, reproducibly checked and not included in source checksums.
SHA-256 checks detect accidental changes, not malicious changes to both data and manifest.

## Quality report fields

`passed`, `error_count`, `errors` report integrity; schema/checksum errors raise explicitly
before a report can be produced. They are not caught or relabeled as successful validation.
`notes` describe interpretation limits. `profile` describes rows and deliberate missingness:

- `patients`, `encounters`, `symptom_records`: source cardinalities.
- `laboratory_revision_rows`, `logical_lab_results`: history vs latest logical results.
- `repeat_patient_day_groups`, `extra_encounters_on_repeat_patient_days`: groups needing patient/day deduplication and their excess visits.
- `assessment_statuses`, `symptom_statuses`, `coverage_days`: category counts.
- `missing_temperatures`, `missing_respiratory_onsets`: encounter nulls.
- `present_symptoms_without_onset`: current, self, present observations with unknown onset.
- `encounters_without_lab_orders`: encounters with no laboratory rows, not necessarily patients never tested elsewhere.
- `latest_lab_statuses`, `latest_lab_values`: one latest row per logical result at the snapshot.
- `corrected_results`: latest corrected logical results.
- `results_available_over_24h_after_collection`: latest collected results with availability delay >24 hours.
- `encounters_with_multiple_positive_pathogens`: descriptive fixture coverage, not patient-level co-infection analysis.
- `ili_encounters`: met/not-met/insufficient encounter counts, not daily deduplicated patient counts.
- `period_unique_current_symptomatic_patients`: distinct patients with any qualifying tracked symptom over the full visit period.
