"""Validate synthetic source data and report quality, without exposing an API.

Input: four versioned JSON files or a validated SurveillanceDataset.
Output: explicit integrity errors and descriptive coverage/missingness counts.
No patient-level conversion metrics, predictions or extractor calls.
"""

import hashlib
import json
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from schemas.surveillance import PATHOGENS, SYMPTOMS, SurveillanceDataset

DEFAULT_DIRECTORY = Path(__file__).resolve().parents[1] / "data" / "surveillance"
DATA_FILES = {"encounters.json": "encounters", "symptoms.json": "symptoms",
              "laboratory_results.json": "laboratory_results"}


def load_dataset(directory: Path = DEFAULT_DIRECTORY) -> SurveillanceDataset:
    """Read only the declared local datasets and verify exact bytes and row counts."""
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if set(manifest["files"]) != set(DATA_FILES):
        raise ValueError("Manifest must describe exactly the three surveillance data files.")
    payload = {"manifest": manifest}
    for name, key in DATA_FILES.items():
        content = (directory / name).read_bytes()
        digest = manifest["files"][name]
        if hashlib.sha256(content).hexdigest() != digest["sha256"]:
            raise ValueError(f"Checksum mismatch: {name}")
        rows = json.loads(content)
        if not isinstance(rows, list) or len(rows) != digest["rows"]:
            raise ValueError(f"Row count mismatch: {name}")
        payload[key] = rows
    return SurveillanceDataset.model_validate(payload)


def current_self_symptom(record) -> bool:
    return record.status == "present" and record.experiencer == "self" and record.temporality == "current"


def assess_ili(encounter, symptoms, timezone: str = "Asia/Taipei") -> str:
    """WHO-based prototype eligibility, not a diagnosis or a change to frozen v4.

    Calendar-day boundary is explicit: visit_date - 10 <= respiratory_onset <= visit_date.
    Missing required information is insufficient, unless another known criterion rules it out.
    """
    visit_date = encounter.visited_at.astimezone(ZoneInfo(timezone)).date()
    cough = next((row for row in symptoms if row.symptom_id == "cough"), None)
    age = (visit_date - encounter.respiratory_onset_date).days if encounter.respiratory_onset_date else None
    cough_present = cough is not None and current_self_symptom(cough)
    cough_absent = cough is not None and cough.experiencer == "self" and (
        cough.status == "absent" or cough.temporality in ("past", "resolved"))
    if (encounter.acute_respiratory_illness == "absent" or cough_absent
            or (encounter.measured_temp_c is not None and encounter.measured_temp_c < 38)
            or (age is not None and not 0 <= age <= 10)):
        return "not_met"
    if (encounter.acute_respiratory_illness == "unknown" or encounter.measured_temp_c is None
            or age is None or not cough_present):
        return "insufficient_information"
    return "met"


def latest_results(dataset: SurveillanceDataset, as_of=None):
    """Select the highest available revision at a snapshot; never use a future correction."""
    cutoff = as_of or dataset.manifest.snapshot_at
    if cutoff.tzinfo is None or cutoff.utcoffset() is None:
        raise ValueError("as_of must include a timezone.")
    if cutoff > dataset.manifest.snapshot_at:
        raise ValueError("as_of cannot exceed the dataset snapshot.")
    latest = {}
    for row in dataset.laboratory_results:
        if row.available_at <= cutoff and (row.result_id not in latest or row.revision > latest[row.result_id].revision):
            latest[row.result_id] = row
    return list(latest.values())


def validate_dataset(dataset: SurveillanceDataset) -> dict:
    """Check foreign keys, duplicate grains, lifecycle, coverage and manifest consistency."""
    errors = []
    manifest = dataset.manifest
    zone = ZoneInfo(manifest.reporting_timezone)
    encounter_map = {row.encounter_id: row for row in dataset.encounters}

    def unique(values, name):
        for key, count in Counter(values).items():
            if count > 1:
                errors.append(f"duplicate {name}: {key}")

    unique([row.encounter_id for row in dataset.encounters], "encounter_id")
    unique([row.symptom_record_id for row in dataset.symptoms], "symptom_record_id")
    unique([(row.encounter_id, row.symptom_id) for row in dataset.symptoms], "encounter/symptom")
    unique([row.result_record_id for row in dataset.laboratory_results], "result_record_id")
    unique([(row.result_id, row.revision) for row in dataset.laboratory_results], "result/revision")
    unique([day.date for day in manifest.coverage], "coverage date")
    if manifest.period_start > manifest.period_end:
        errors.append("period_start is after period_end")
    expected_days = set()
    day = manifest.period_start
    while day <= manifest.period_end:
        expected_days.add(day)
        day += timedelta(days=1)
    if {row.date for row in manifest.coverage} != expected_days:
        errors.append("coverage must contain every reporting day exactly once")
    if manifest.snapshot_at.astimezone(zone).date() <= manifest.period_end:
        errors.append("snapshot must follow the encounter coverage period")
    if manifest.patient_count != len({row.patient_id for row in dataset.encounters}):
        errors.append("manifest patient_count mismatch")
    if manifest.encounter_count != len(dataset.encounters):
        errors.append("manifest encounter_count mismatch")
    if set(manifest.symptom_ids) != set(SYMPTOMS) or len(manifest.symptom_ids) != len(SYMPTOMS):
        errors.append("manifest symptom catalog mismatch")
    if set(manifest.pathogen_ids) != set(PATHOGENS) or len(manifest.pathogen_ids) != len(PATHOGENS):
        errors.append("manifest pathogen catalog mismatch")
    if set(manifest.files) != set(DATA_FILES):
        errors.append("manifest file catalog mismatch")
    for name, key in DATA_FILES.items():
        if name in manifest.files and manifest.files[name].rows != len(getattr(dataset, key)):
            errors.append(f"manifest row count mismatch: {name}")

    coverage = {row.date: row.status for row in manifest.coverage}
    symptoms_by_encounter = defaultdict(list)
    for row in dataset.symptoms:
        symptoms_by_encounter[row.encounter_id].append(row)
        encounter = encounter_map.get(row.encounter_id)
        if encounter is None or row.patient_id != encounter.patient_id:
            errors.append(f"symptom patient/encounter mismatch: {row.symptom_record_id}")
            continue
        if not encounter.visited_at <= row.observed_at <= manifest.snapshot_at:
            errors.append(f"symptom observation outside encounter/snapshot: {row.symptom_record_id}")
        if row.onset_date and row.onset_date > encounter.visited_at.astimezone(zone).date():
            errors.append(f"symptom onset after visit: {row.symptom_record_id}")
        if row.status != "present" and row.onset_date is not None:
            errors.append(f"non-present symptom has onset: {row.symptom_record_id}")

    for row in dataset.encounters:
        local_date = row.visited_at.astimezone(zone).date()
        if local_date not in expected_days or row.visited_at > manifest.snapshot_at:
            errors.append(f"visit outside period/snapshot: {row.encounter_id}")
        if coverage.get(local_date) == "missing":
            errors.append(f"visit on missing-coverage day: {row.encounter_id}")
        if row.respiratory_onset_date and row.respiratory_onset_date > local_date:
            errors.append(f"respiratory onset after visit: {row.encounter_id}")
        if row.temperature_measured_at and not row.visited_at <= row.temperature_measured_at <= manifest.snapshot_at:
            errors.append(f"temperature outside encounter/snapshot: {row.encounter_id}")
        observations = symptoms_by_encounter[row.encounter_id]
        if row.assessment_status == "missing":
            if observations or row.measured_temp_c is not None or row.acute_respiratory_illness != "unknown" or row.respiratory_onset_date:
                errors.append(f"missing assessment contains assessed fields: {row.encounter_id}")
        else:
            if {item.symptom_id for item in observations} != set(SYMPTOMS):
                errors.append(f"assessment needs all seven symptom states: {row.encounter_id}")
            unknown = any(item.status == "unknown" for item in observations)
            if (row.assessment_status == "partial") != unknown:
                errors.append(f"assessment status/unknown mismatch: {row.encounter_id}")

    revisions = defaultdict(list)
    order_identity, specimen_identity, order_targets = {}, {}, {}
    for row in dataset.laboratory_results:
        revisions[row.result_id].append(row)
        encounter = encounter_map.get(row.encounter_id)
        if encounter is None or row.patient_id != encounter.patient_id:
            errors.append(f"lab patient/encounter mismatch: {row.result_record_id}")
        elif row.ordered_at < encounter.visited_at:
            errors.append(f"lab order before visit: {row.result_record_id}")
        if row.available_at > manifest.snapshot_at:
            errors.append(f"lab availability after snapshot: {row.result_record_id}")
        identity = (row.patient_id, row.encounter_id, row.method, row.ordered_at)
        if order_identity.setdefault(row.order_id, identity) != identity:
            errors.append(f"order identity mismatch: {row.order_id}")
        if row.specimen_id:
            specimen = (row.patient_id, row.encounter_id, row.collected_at, row.method)
            if specimen_identity.setdefault(row.specimen_id, specimen) != specimen:
                errors.append(f"specimen identity mismatch: {row.specimen_id}")
        target = (row.order_id, row.pathogen_id)
        if order_targets.setdefault(target, row.result_id) != row.result_id:
            errors.append(f"duplicate order/pathogen logical result: {target}")

    for result_id, history in revisions.items():
        history.sort(key=lambda row: row.revision)
        if [row.revision for row in history] != list(range(1, len(history) + 1)):
            errors.append(f"non-contiguous revisions: {result_id}")
        for previous, current in zip(history, history[1:]):
            immutable = ("patient_id", "encounter_id", "order_id", "pathogen_id", "method", "ordered_at")
            if any(getattr(previous, key) != getattr(current, key) for key in immutable):
                errors.append(f"revision changed identity: {result_id}")
            if previous.collected_at is not None and (previous.collected_at, previous.specimen_id) != (current.collected_at, current.specimen_id):
                errors.append(f"revision changed collected specimen: {result_id}")
            if current.available_at <= previous.available_at:
                errors.append(f"revision availability not increasing: {result_id}")
            allowed = {"pending": {"final", "cancelled"}, "final": {"corrected"}, "corrected": {"corrected"}, "cancelled": set()}
            if current.status not in allowed[previous.status]:
                errors.append(f"invalid revision transition: {result_id}")

    latest = latest_results(dataset)
    tested_encounters = {row.encounter_id for row in latest}
    visits_per_patient_day = Counter((row.patient_id, row.visited_at.astimezone(zone).date()) for row in dataset.encounters)
    positives_by_encounter = defaultdict(set)
    for row in latest:
        if row.value == "positive":
            positives_by_encounter[row.encounter_id].add(row.pathogen_id)
    present = [row for row in dataset.symptoms if current_self_symptom(row)]
    profile = {
        "patients": len({row.patient_id for row in dataset.encounters}),
        "encounters": len(dataset.encounters), "symptom_records": len(dataset.symptoms),
        "laboratory_revision_rows": len(dataset.laboratory_results), "logical_lab_results": len(latest),
        "repeat_patient_day_groups": sum(count > 1 for count in visits_per_patient_day.values()),
        "extra_encounters_on_repeat_patient_days": sum(count - 1 for count in visits_per_patient_day.values()),
        "assessment_statuses": dict(sorted(Counter(row.assessment_status for row in dataset.encounters).items())),
        "symptom_statuses": dict(sorted(Counter(row.status for row in dataset.symptoms).items())),
        "coverage_days": dict(sorted(Counter(row.status for row in manifest.coverage).items())),
        "missing_temperatures": sum(row.measured_temp_c is None for row in dataset.encounters),
        "missing_respiratory_onsets": sum(row.respiratory_onset_date is None for row in dataset.encounters),
        "present_symptoms_without_onset": sum(row.onset_date is None for row in present),
        "encounters_without_lab_orders": len(dataset.encounters) - len(tested_encounters),
        "latest_lab_statuses": dict(sorted(Counter(row.status for row in latest).items())),
        "latest_lab_values": dict(sorted(Counter(row.value or "no_final_value" for row in latest).items())),
        "corrected_results": sum(row.status == "corrected" for row in latest),
        "results_available_over_24h_after_collection": sum(row.collected_at is not None and row.available_at - row.collected_at > timedelta(days=1) for row in latest),
        "encounters_with_multiple_positive_pathogens": sum(len(values) > 1 for values in positives_by_encounter.values()),
        "ili_encounters": dict(sorted(Counter(assess_ili(row, symptoms_by_encounter[row.encounter_id]) for row in dataset.encounters).items())),
        "period_unique_current_symptomatic_patients": len({row.patient_id for row in present}),
    }
    return {"dataset_id": manifest.dataset_id, "synthetic": True,
            "snapshot_at": manifest.snapshot_at.isoformat(), "passed": not errors,
            "error_count": len(errors), "errors": errors,
            "notes": ["Missing/partial coverage is deliberate; missing days are not zero-patient days.",
                      "Profiles describe synthetic source records, not clinical findings or validated surveillance performance.",
                      "A lab order is not proof of specimen collection; no order is not a negative result.",
                      "Multiple positive pathogens in one encounter is a data scenario, not a validated co-infection analysis."],
            "profile": profile}
