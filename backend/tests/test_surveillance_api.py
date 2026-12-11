"""Small hand-built population plus committed-data API contract/reconciliation tests."""

from datetime import date, timedelta
from unittest.mock import patch

import pytest

from dependencies import get_surveillance_service
from practice4 import fever_example
from repositories.surveillance_repository import SurveillanceRepository
from schemas.surveillance import (
    SYMPTOMS, SummaryResponse, SurveillanceDataset, SurveillanceQuery, SymptomsResponse, TrendsResponse,
)
from scripts.generate_surveillance import generate_dataset
from services.surveillance_service import SurveillanceService


def by_id(metrics):
    return {row.metric_id: row for row in metrics}


@pytest.fixture(scope="module")
def small_dataset():
    """Explicit expected patient identities; no stochastic expected count calculations."""
    seed = generate_dataset().model_dump(mode="json")
    encounters, symptoms, labs = [], [], []
    # day, patient, present symptoms, setting, missing assessment
    specifications = [(1, 1, ["fever", "cough"], "inpatient", False),
                      (1, 1, ["fever", "cough"], "emergency", False),
                      (1, 2, ["fatigue"], "outpatient", False),
                      (2, 1, ["cough"], "inpatient", False),
                      (2, 3, ["fever"], "outpatient", False),
                      (3, 4, [], "outpatient", False),
                      (4, 5, ["fever"], "outpatient", False),
                      (7, 6, ["fever", "cough"], "outpatient", False),
                      (8, 7, [], "outpatient", True),
                      (9, 8, ["cough"], "outpatient", False)]
    for i, (day, patient, present, setting, missing) in enumerate(specifications, 1):
        instant = f"2026-06-{day:02d}T09:{i:02d}:00+08:00"
        e = {**seed["encounters"][0], "encounter_id": f"SYN-SW-E{i:04d}", "patient_id": f"SYN-SW-P{patient:04d}",
             "visited_at": instant, "visit_type": setting, "assessment_status": "missing" if missing else "complete",
             "measured_temp_c": None if missing or i == 10 else 38.2 if "fever" in present else 36.5,
             "temperature_measured_at": None if missing or i == 10 else instant,
             "acute_respiratory_illness": "unknown" if missing else "present",
             "respiratory_onset_date": None if missing else "2026-05-01" if i == 8 else "2026-05-30"}
        encounters.append(e)
        if not missing:
            for key in SYMPTOMS:
                symptoms.append({**seed["symptoms"][0], "symptom_record_id": f"SYN-SW-S{len(symptoms) + 1:05d}",
                                 "encounter_id": e["encounter_id"], "patient_id": e["patient_id"], "symptom_id": key,
                                 "status": "present" if key in present else "absent", "observed_at": instant,
                                 "onset_date": e["respiratory_onset_date"] if key in present else None,
                                 "onset_precision": "day" if key in present else "unknown"})

    def lab(number, encounter, pathogen, value="positive", revision=1, available="2026-06-02T02:00:00+08:00", collected="2026-06-01T16:30:00Z", status="final"):
        e = encounters[encounter - 1]
        r = {**seed["laboratory_results"][0], "result_id": f"SYN-SW-R{number:05d}",
             "result_record_id": f"SYN-SW-R{number:05d}-V{revision}", "revision": revision,
             "supersedes_revision": revision - 1 if revision > 1 else None,
             "encounter_id": e["encounter_id"], "patient_id": e["patient_id"],
             "order_id": f"SYN-SW-O{number:04d}", "specimen_id": f"SYN-SW-SP{number:04d}" if collected else None,
             "ordered_at": e["visited_at"], "collected_at": collected,
             "resulted_at": available if status in ("final", "corrected") else None,
             "available_at": available, "pathogen_id": pathogen, "status": status, "value": value}
        labs.append(r)
    lab(1, 1, "COVID19", "negative")
    lab(1, 1, "COVID19", revision=2, available="2026-06-03T02:00:00+08:00", status="corrected")
    lab(2, 2, "COVID19")  # Same patient, separate specimen, one positive patient on June 2.
    lab(3, 1, "FLU_A")    # Multiple pathogens in the same patient.
    lab(4, 3, "FLU_B", None, collected=None, status="pending")
    lab(5, 3, "FLU_A", "indeterminate")
    manifest = seed["manifest"]
    manifest.update(period_end="2026-06-10", encounter_count=len(encounters), patient_count=8)
    manifest["coverage"] = [{"date": f"2026-06-{day:02d}", "status": "partial" if day == 4 else "missing" if day == 5 else "complete", "note": "Hand-built synthetic test coverage."} for day in range(1, 11)]
    for name, rows in (("encounters.json", encounters), ("symptoms.json", symptoms), ("laboratory_results.json", labs)):
        manifest["files"][name]["rows"] = len(rows)
    return SurveillanceDataset.model_validate({"manifest": manifest, "encounters": encounters,
                                               "symptoms": symptoms, "laboratory_results": labs})


@pytest.fixture(scope="module")
def service(small_dataset):
    return SurveillanceService(SurveillanceRepository(small_dataset))


def query(start="2026-06-01", end="2026-06-02", **kwargs):
    return SurveillanceQuery(start_date=start, end_date=end, **kwargs)


def test_daily_unique_patients_and_overlap(service):
    response = service.summary(query(end="2026-06-01"), "test")
    metrics = by_id(response.data.snapshot.metrics)
    assert metrics["fever"].count == metrics["cough"].count == metrics["fatigue"].count == 1
    assert metrics["total_symptomatic"].count == 2  # P1 has two symptoms/two visits; P2 fatigue.
    assert metrics["ili"].count == 1
    assert response.data.snapshot.quality.observed_encounters == 3
    assert response.data.snapshot.quality.observed_patients == 2


def test_period_uniques_are_not_daily_sums(service):
    summary = service.summary(query(), "test")
    period = by_id(summary.data.period_unique_patients.metrics)
    assert period["fever"].count == 2  # P1/P3
    assert period["cough"].count == 1  # P1 on both dates
    assert period["total_symptomatic"].count == 3  # P1/P2/P3


def test_lab_collection_timezone_repeat_specimens_and_pathogens(service):
    summary = service.summary(query(start="2026-06-02"), "test")
    metrics = by_id(summary.data.snapshot.metrics)
    assert metrics["COVID19"].observed_count == 1
    assert metrics["FLU_A"].observed_count == 1
    assert metrics["FLU_B"].observed_count == 0
    assert metrics["COVID19"].count is None
    assert metrics["COVID19"].coverage == "unknown"
    # Orders belong to June 1 visits, but specimens fall on June 2 in Taipei.
    assert by_id(service.summary(query(end="2026-06-01"), "test").data.snapshot.metrics)["COVID19"].observed_count == 0


def test_corrected_result_is_selected_at_available_boundary(service):
    before = service.summary(query(as_of="2026-06-03T01:59:59+08:00", visit_type="inpatient"), "test")
    at = service.summary(query(as_of="2026-06-03T02:00:00+08:00", visit_type="inpatient"), "test")
    assert by_id(before.data.snapshot.metrics)["COVID19"].observed_count == 0
    assert by_id(at.data.snapshot.metrics)["COVID19"].observed_count == 1


def test_positive_corrected_to_negative_is_removed(service, small_dataset):
    payload = small_dataset.model_dump(mode="json")
    payload["laboratory_results"][0]["value"] = "positive"
    payload["laboratory_results"][1]["value"] = "negative"
    changed = SurveillanceService(SurveillanceRepository(SurveillanceDataset.model_validate(payload)))
    metrics = by_id(changed.summary(query(visit_type="inpatient"), "test").data.snapshot.metrics)
    assert metrics["COVID19"].observed_count == 0


def test_pending_untested_and_indeterminate_are_not_negatives(service):
    summary = service.summary(query(), "test")
    context = summary.data.laboratory_context
    assert context.pending == context.uncollected == context.indeterminate == 1
    assert context.observed_encounters_without_visible_orders == 2
    assert by_id(summary.data.snapshot.metrics)["FLU_B"].observed_count == 0


def test_symptom_selection_changes_series_not_total_union_or_ili(service):
    response = service.symptoms(query(end="2026-06-01", symptom=["fever", "fever"]), "test")
    assert [row.metric_id for row in response.data.distribution] == ["fever"]
    assert response.data.total_symptomatic.count == 2
    assert response.data.ili.count == 1


def test_visit_type_filters_explicit_parent_of_lab_result(service):
    response = service.summary(query(visit_type="outpatient"), "test")
    assert by_id(response.data.snapshot.metrics)["fever"].count == 1  # P3
    assert by_id(response.data.snapshot.metrics)["COVID19"].observed_count == 0


@pytest.mark.parametrize("day,coverage,count,observed", [(3, "complete", 0, 0), (4, "partial", None, 1),
                                                        (5, "missing", None, 0), (6, "complete", 0, 0)])
def test_zero_partial_missing_and_separate_lab_coverage(service, day, coverage, count, observed):
    metrics = by_id(service.summary(query(end=f"2026-06-{day:02d}"), "test").data.snapshot.metrics)
    assert (metrics["fever"].coverage, metrics["fever"].count, metrics["fever"].observed_count) == (coverage, count, observed)
    assert metrics["COVID19"].coverage == "unknown"
    assert metrics["COVID19"].count is None


def test_period_total_keeps_observed_count_when_coverage_missing(service):
    response = service.summary(query(end="2026-06-06"), "test")
    fever = by_id(response.data.period_unique_patients.metrics)["fever"]
    assert fever.count is None and fever.observed_count == 3 and fever.coverage == "missing"


def test_previous_day_comparison_and_zero_baseline(service):
    first = by_id(service.summary(query(), "test").data.snapshot.metrics)["fever"].previous_day
    assert (first.status, first.count, first.delta, first.percent_change) == ("available", 1, 0, 0)
    zero = by_id(service.summary(query(end="2026-06-03"), "test").data.snapshot.metrics)["cough"].previous_day
    assert (zero.delta, zero.percent_change) == (-1, -100)
    zero_baseline = by_id(service.summary(query(end="2026-06-04"), "test").data.snapshot.metrics)["cough"].previous_day
    assert zero_baseline.status == "unavailable"  # Current day incomplete, not a zero baseline.
    baseline = by_id(service.summary(query(start="2026-06-07", end="2026-06-07"), "test").data.snapshot.metrics)["fever"].previous_day
    assert (baseline.status, baseline.count, baseline.delta, baseline.percent_change) == ("zero_baseline", 0, 1, None)


def test_previous_day_outside_manifest_is_unavailable(service):
    previous = by_id(service.summary(query(end="2026-06-01"), "test").data.snapshot.metrics)["fever"].previous_day
    assert previous.count is None and previous.delta is None and previous.status == "unavailable"


def test_rolling_lookback_includes_zeros_and_blocks_incomplete_days(service, small_dataset):
    point = service.trends(query(start="2026-06-07", end="2026-06-07", rolling_window=7), "test").data.points[0]
    average = by_id(point.rolling_averages)["fever"]
    assert average.value is None and average.complete_days == 5
    assert by_id(point.rolling_averages)["COVID19"].complete_days == 0
    payload = small_dataset.model_dump(mode="json")
    for row in payload["manifest"]["coverage"]:
        row["status"] = "complete"
    complete = SurveillanceService(SurveillanceRepository(SurveillanceDataset.model_validate(payload)))
    point = complete.trends(query(start="2026-06-07", end="2026-06-07", rolling_window=7), "test").data.points[0]
    assert by_id(point.rolling_averages)["fever"].value == pytest.approx(4 / 7)
    assert by_id(point.rolling_averages)["fever"].complete_days == 7
    first = complete.trends(query(end="2026-06-01", rolling_window=7), "test").data.points[0]
    assert by_id(first.rolling_averages)["fever"].value is None  # No pre-manifest coverage.


def test_ili_met_not_met_and_insufficient_information(service):
    assert by_id(service.summary(query(end="2026-06-01"), "test").data.snapshot.metrics)["ili"].count == 1
    assert by_id(service.summary(query(end="2026-06-07"), "test").data.snapshot.metrics)["ili"].count == 0
    last = service.summary(query(end="2026-06-09"), "test")
    assert last.data.snapshot.quality.ili_insufficient_patients == 1


def test_historical_visibility_blocks_future_symptoms_measurements_and_days(service):
    response = service.summary(query(end="2026-06-01", as_of="2026-06-01T09:00:00+08:00"), "test")
    assert response.data.snapshot.quality.observed_encounters == 0
    assert all(row.observed_count == 0 for row in response.data.snapshot.metrics)
    future = service.summary(query(as_of="2026-06-01T10:00:00+08:00"), "test")
    fever = by_id(future.data.snapshot.metrics)["fever"]
    assert fever.count is None and fever.observed_count == 0 and fever.coverage == "future"
    open_day = by_id(service.summary(query(end="2026-06-01", as_of="2026-06-01T12:00:00+08:00"), "test").data.snapshot.metrics)["fever"]
    assert open_day.count is None and open_day.observed_count == 1 and open_day.coverage == "partial"


def test_historical_ili_excludes_temperature_not_yet_measured(small_dataset):
    payload = small_dataset.model_dump(mode="json")
    for encounter in payload["encounters"][:2]:
        encounter["temperature_measured_at"] = "2026-06-01T10:00:00+08:00"
    service = SurveillanceService(SurveillanceRepository(SurveillanceDataset.model_validate(payload)))
    before = service.summary(query(end="2026-06-01", as_of="2026-06-01T09:30:00+08:00"), "test")
    at = service.summary(query(end="2026-06-01", as_of="2026-06-01T10:00:00+08:00"), "test")
    assert by_id(before.data.snapshot.metrics)["ili"].observed_count == 0
    assert before.data.snapshot.quality.ili_insufficient_patients == 1
    assert by_id(at.data.snapshot.metrics)["ili"].observed_count == 1


def test_observation_time_and_noncurrent_symptoms_are_filtered(small_dataset):
    payload = small_dataset.model_dump(mode="json")
    for row in payload["symptoms"]:
        if row["symptom_id"] == "fever":
            row["experiencer"] = "family"
        if row["symptom_id"] == "fatigue":
            row["temporality"] = "resolved"
        if row["symptom_id"] == "cough":
            row["observed_at"] = row["observed_at"].replace("T09:", "T11:")
    service = SurveillanceService(SurveillanceRepository(SurveillanceDataset.model_validate(payload)))
    early = service.summary(query(end="2026-06-01", as_of="2026-06-01T10:00:00+08:00"), "test")
    metrics = by_id(early.data.snapshot.metrics)
    assert all(metrics[key].observed_count == 0 for key in ("fever", "fatigue", "cough", "total_symptomatic"))
    later = service.summary(query(end="2026-06-01"), "test")
    assert by_id(later.data.snapshot.metrics)["cough"].count == 1
    assert by_id(later.data.snapshot.metrics)["total_symptomatic"].count == 1


def test_equivalent_timezone_cutoffs_have_equal_observed_counts(service):
    local = service.summary(query(as_of="2026-06-03T02:00:00+08:00"), "test")
    utc = service.summary(query(as_of="2026-06-02T18:00:00Z"), "test")
    assert local.data == utc.data


@pytest.mark.parametrize("parameters", [
    {"start_date": "bad"}, {"end_date": "2026-02-30"},
    {"start_date": "2026-06-10", "end_date": "2026-06-01"},
    {"start_date": "2026-05-31"}, {"end_date": "2026-12-01"},
    {"selected_date": "2026-05-31"}, {"visit_type": "staff"}, {"symptom": "unknown"},
    {"rolling_window": "3"}, {"rolling_window": "7.0"},
    {"as_of": "2026-06-01T12:00:00"}, {"as_of": "bad"},
    {"as_of": "2026-05-31T23:59:59+08:00"}, {"as_of": "2026-12-06T00:00:01+08:00"},
    {"unrecognized": "parameter"},
])
def test_invalid_query_has_standard_error_and_request_id(client, parameters):
    response = client.get("/api/surveillance/summary", params=parameters, headers={"X-Request-ID": "surveillance-test"})
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "INVALID_REQUEST"
    assert error["request_id"] == response.headers["X-Request-ID"] == "surveillance-test"
    assert error["stage"] == "api.surveillance.summary"


@pytest.mark.parametrize("endpoint,schema", [("summary", SummaryResponse), ("trends", TrendsResponse), ("symptoms", SymptomsResponse)])
def test_endpoint_response_schemas_defaults_and_boundaries(client, endpoint, schema):
    response = client.get(f"/api/surveillance/{endpoint}", params={"start_date": "2026-06-01", "end_date": "2026-06-02", "rolling_window": 7})
    assert response.status_code == 200, response.text
    body = schema.model_validate(response.json())
    assert body.meta.filters.selected_date == date(2026, 6, 2)
    assert body.meta.filters.rolling_window == 7
    assert body.meta.reporting_timezone == "Asia/Taipei"
    assert body.meta.request_id == response.headers["X-Request-ID"]
    assert len(body.meta.definitions) == 12
    assert all(row.denominator is None for row in body.meta.definitions)
    assert body.meta.synthetic
    if endpoint == "trends":
        assert [point.date for point in body.data.points] == [date(2026, 6, 1), date(2026, 6, 2)]


def test_default_dates_and_real_dataset_selection(client):
    response = client.get("/api/surveillance/summary")
    filters = response.json()["meta"]["filters"]
    assert (filters["start_date"], filters["end_date"], filters["selected_date"]) == ("2026-06-01", "2026-11-30", "2026-11-30")
    response = client.get("/api/surveillance/symptoms", params=[("symptom", "fever"), ("symptom", "cough")])
    assert response.status_code == 200
    assert [row["metric_id"] for row in response.json()["data"]["distribution"]] == ["fever", "cough"]


def test_three_endpoints_share_counts(client):
    params = {"start_date": "2026-06-15", "end_date": "2026-06-16", "selected_date": "2026-06-15"}
    summary = client.get("/api/surveillance/summary", params=params).json()["data"]["snapshot"]
    trends = client.get("/api/surveillance/trends", params=params).json()["data"]["points"][0]
    symptoms = client.get("/api/surveillance/symptoms", params=params).json()["data"]
    assert {row["metric_id"]: row["observed_count"] for row in summary["metrics"]} == {row["metric_id"]: row["observed_count"] for row in trends["metrics"]}
    assert symptoms["distribution"][0] == summary["metrics"][0]


@pytest.mark.parametrize("failure", [ValueError("Broken synthetic checksum"), FileNotFoundError("Missing source file"), KeyError("files")])
def test_unavailable_data_returns_503_and_does_not_break_existing_api(client, failure):
    get_surveillance_service.cache_clear()
    try:
        with patch("dependencies.SurveillanceRepository.load", side_effect=failure):
            response = client.get("/api/surveillance/summary")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "SURVEILLANCE_DATA_UNAVAILABLE"
        assert response.headers["X-Request-ID"] == response.json()["error"]["request_id"]
        assert client.get("/api/infections").status_code == 200
    finally:
        get_surveillance_service.cache_clear()


def test_practice_file_reconciles_real_api_without_counting_encounter_duplicates(client):
    for day in ("2026-06-01", "2026-06-15", "2026-07-12", "2026-08-15"):
        practice = fever_example(date.fromisoformat(day))
        response = client.get("/api/surveillance/summary", params={"start_date": day, "end_date": day}).json()
        metric = response["data"]["snapshot"]["metrics"][0]
        assert (practice["count"], practice["observed_count"]) == (metric["count"], metric["observed_count"])


def test_query_openapi_and_phase_scope(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {key for key in paths if key.startswith("/api/surveillance")} == {"/api/surveillance/summary", "/api/surveillance/trends", "/api/surveillance/symptoms", "/api/surveillance/outcomes"}
    parameters = paths["/api/surveillance/trends"]["get"]["parameters"]
    assert {row["name"] for row in parameters} == {"start_date", "end_date", "selected_date", "visit_type", "symptom", "as_of", "rolling_window"}
    assert all(set(paths[path]) == {"get"} for path in paths if path.startswith("/api/surveillance"))
