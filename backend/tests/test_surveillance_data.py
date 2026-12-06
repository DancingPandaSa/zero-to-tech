"""Phase 1 source-data tests. No surveillance endpoints or extractor changes."""

import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas.surveillance import SurveillanceDataset
from scripts.generate_surveillance import SEED, dataset_files, generate_dataset, json_bytes
from services.surveillance_validation import (
    DEFAULT_DIRECTORY, assess_ili, current_self_symptom, latest_results, load_dataset, validate_dataset,
)


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset()


def modified(dataset, mutate):
    payload = dataset.model_dump(mode="json")
    mutate(payload)
    return SurveillanceDataset.model_validate(payload)


def test_fixed_seed_and_committed_files_are_reproducible(dataset):
    assert dataset_files(dataset) == dataset_files(generate_dataset())
    for name, expected in dataset_files(dataset).items():
        assert (DEFAULT_DIRECTORY / name).read_bytes() == expected
    report = validate_dataset(dataset)
    assert (DEFAULT_DIRECTORY / "quality_report.json").read_bytes() == json_bytes(report)
    assert load_dataset() == dataset


def test_different_seed_changes_observations_but_preserves_integrity(dataset):
    other = generate_dataset(SEED + 1)
    assert dataset.encounters != other.encounters
    assert validate_dataset(other)["passed"]


def test_population_and_scenarios(dataset):
    report = validate_dataset(dataset)
    assert report["errors"] == []
    profile = report["profile"]
    assert (profile["patients"], profile["encounters"]) == (600, 900)
    for key in ("repeat_patient_day_groups", "corrected_results", "encounters_without_lab_orders",
                "missing_temperatures", "missing_respiratory_onsets", "present_symptoms_without_onset",
                "results_available_over_24h_after_collection", "encounters_with_multiple_positive_pathogens"):
        assert profile[key] > 0, key
    assert set(profile["latest_lab_statuses"]) == {"pending", "final", "corrected", "cancelled"}
    assert set(profile["latest_lab_values"]) == {"positive", "negative", "indeterminate", "no_final_value"}
    assert set(profile["ili_encounters"]) == {"met", "not_met", "insufficient_information"}
    assert set(profile["symptom_statuses"]) == {"present", "absent", "uncertain", "unknown"}
    assert all(row.source_type == "structured_synthetic" for row in dataset.symptoms)


def test_missing_coverage_is_not_a_zero_patient_day(dataset):
    dates = {day.date.isoformat(): day.status for day in dataset.manifest.coverage}
    assert dates["2026-07-12"] == "missing"
    assert dates["2026-06-15"] == "complete"
    assert not any(row.visited_at.date().isoformat() in ("2026-07-12", "2026-06-15") for row in dataset.encounters)
    assert len(dates) == 183


@pytest.mark.parametrize("index,expected", [(0, "met"), (5, "insufficient_information"),
                                          (6, "not_met"), (7, "insufficient_information"),
                                          (8, "met"), (9, "not_met")])
def test_ili_learning_fixtures_and_exact_ten_day_boundary(dataset, index, expected):
    encounter = dataset.encounters[index]
    observations = [row for row in dataset.symptoms if row.encounter_id == encounter.encounter_id]
    assert assess_ili(encounter, observations) == expected


def test_ili_missing_temperature_and_unknown_cough_are_not_met_by_assumption(dataset):
    encounter = dataset.encounters[0]
    observations = [row for row in dataset.symptoms if row.encounter_id == encounter.encounter_id]
    assert assess_ili(encounter.model_copy(update={"measured_temp_c": None, "temperature_measured_at": None}), observations) == "insufficient_information"
    assert assess_ili(encounter.model_copy(update={"measured_temp_c": 37.9}), observations) == "not_met"
    for update in ({"status": "uncertain"}, {"experiencer": "family"}):
        changed = [row.model_copy(update=update) if row.symptom_id == "cough" else row for row in observations]
        assert assess_ili(encounter, changed) == "insufficient_information"


def test_current_self_filter_and_same_day_patient_deduplication(dataset):
    observations = [row for row in dataset.symptoms if row.encounter_id in ("SYN-SW-E0001", "SYN-SW-E0601") and row.symptom_id == "fever"]
    assert len(observations) == 2
    assert len({row.patient_id for row in observations if current_self_symptom(row)}) == 1
    for update in ({"status": "unknown"}, {"status": "absent"}, {"status": "uncertain"},
                   {"temporality": "resolved"}, {"temporality": "past"}, {"experiencer": "other"}):
        assert not current_self_symptom(observations[0].model_copy(update=update))


def test_result_revisions_do_not_leak_future_corrections(dataset):
    history = [row for row in dataset.laboratory_results if row.result_id == "SYN-SW-R00001"]
    assert [row.value for row in history] == ["negative", "positive"]
    before = {row.result_id: row for row in latest_results(dataset, history[1].available_at - timedelta(seconds=1))}
    at = {row.result_id: row for row in latest_results(dataset, history[1].available_at)}
    assert before[history[0].result_id].value == "negative"
    assert at[history[0].result_id].value == "positive"
    earlier = latest_results(dataset, history[0].ordered_at - timedelta(seconds=1))
    assert history[0].result_id not in {row.result_id for row in earlier}
    with pytest.raises(ValueError, match="timezone"):
        latest_results(dataset, datetime(2026, 6, 1))
    with pytest.raises(ValueError, match="snapshot"):
        latest_results(dataset, dataset.manifest.snapshot_at + timedelta(days=1))


@pytest.mark.parametrize("table,field", [("encounters", "encounter_id"), ("symptoms", "symptom_record_id"),
                                         ("laboratory_results", "result_record_id")])
def test_duplicate_ids_are_reported(dataset, table, field):
    changed = modified(dataset, lambda payload: payload[table].append(payload[table][0].copy()))
    assert any(f"duplicate {field}" in error for error in validate_dataset(changed)["errors"])


def test_duplicate_canonical_symptom_is_detected(dataset):
    def mutate(payload):
        row = {**payload["symptoms"][0], "symptom_record_id": "SYN-SW-S99999"}
        payload["symptoms"].append(row)
    assert any("duplicate encounter/symptom" in error for error in validate_dataset(modified(dataset, mutate))["errors"])


@pytest.mark.parametrize("table", ["symptoms", "laboratory_results"])
def test_broken_patient_or_encounter_links(dataset, table):
    for field, value in (("patient_id", "SYN-SW-P9999"), ("encounter_id", "SYN-SW-E9999")):
        changed = modified(dataset, lambda payload: payload[table][0].update({field: value}))
        assert any("patient/encounter mismatch" in error for error in validate_dataset(changed)["errors"])


@pytest.mark.parametrize("mutate,match", [
    (lambda p: p["encounters"][0].update(visited_at="2026-06-01T12:00:00"), "timezone"),
    (lambda p: p["encounters"][0].update(measured_temp_c=99), "less than or equal"),
    (lambda p: p["laboratory_results"][0].update(available_at="2026-05-01T00:00:00+08:00"), "Expected order"),
    (lambda p: p["laboratory_results"][0].update(status="pending"), "Pending/cancelled"),
    (lambda p: p["symptoms"][0].update(onset_date=None), "precision"),
    (lambda p: p["encounters"][0].update(name="Not an allowed field"), "Extra inputs"),
])
def test_invalid_fields_and_lifecycles_are_rejected(dataset, mutate, match):
    with pytest.raises(ValidationError, match=match):
        modified(dataset, mutate)


def test_revision_chain_and_missing_assessment_are_validated(dataset):
    def broken_revision(payload):
        payload["laboratory_results"][1]["available_at"] = payload["laboratory_results"][0]["available_at"]
        payload["laboratory_results"][1]["resulted_at"] = payload["laboratory_results"][0]["resulted_at"]
    changed = modified(dataset, broken_revision)
    assert any("availability not increasing" in error for error in validate_dataset(changed)["errors"])
    changed = modified(dataset, lambda p: p["encounters"][0].update(assessment_status="missing"))
    assert any("missing assessment contains" in error for error in validate_dataset(changed)["errors"])


def test_coverage_and_counts_cannot_silently_disagree(dataset):
    for mutate in (lambda p: p["manifest"].update(patient_count=601),
                   lambda p: p["manifest"]["coverage"].pop(),
                   lambda p: p["manifest"]["coverage"][0].update(status="missing")):
        assert not validate_dataset(modified(dataset, mutate))["passed"]


def test_checksum_tampering_is_detected(dataset, tmp_path):
    for name, content in dataset_files(dataset).items():
        (tmp_path / name).write_bytes(content)
    assert load_dataset(tmp_path) == dataset
    path = tmp_path / "encounters.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Checksum mismatch: encounters.json"):
        load_dataset(tmp_path)


def test_frozen_v4_rules_still_match_existing_manifest():
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "tests/fixtures/blind_v2/MANIFEST.json").read_text())
    for name, expected in manifest["rules_frozen_before_writing"].items():
        if name.startswith("services/"):
            assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
