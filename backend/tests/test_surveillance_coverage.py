"""Regression checks for supplemental feed assertions and historical completeness."""

from collections import Counter
from datetime import date, datetime, timedelta

import pytest

from repositories.surveillance_repository import SurveillanceRepository
from schemas.surveillance import LaboratoryCoverageSupplement, SurveillanceQuery
from scripts.generate_surveillance_coverage import generate_coverage, supplement_files
from services.surveillance_coverage import DEFAULT_COVERAGE_DIRECTORY, load_coverage, validate_coverage
from services.surveillance_service import SurveillanceService
from services.surveillance_validation import load_dataset


@pytest.fixture(scope="module")
def data():
    return load_dataset()


@pytest.fixture(scope="module")
def coverage(data):
    return generate_coverage(data)


@pytest.fixture(scope="module")
def service(data, coverage):
    return SurveillanceService(SurveillanceRepository(data, coverage))


def metrics(service, day, cutoff=None):
    response = service.summary(SurveillanceQuery(start_date=day, end_date=day, as_of=cutoff), "coverage-test")
    return {row.metric_id: row for row in response.data.snapshot.metrics}


def test_supplement_is_deterministic_and_committed(data, coverage):
    assert supplement_files(coverage) == supplement_files(generate_coverage(data))
    for name, content in supplement_files(coverage).items():
        assert (DEFAULT_COVERAGE_DIRECTORY / name).read_bytes() == content
    assert load_coverage(data) == coverage
    final = {row.collection_date: row.status for row in coverage.events}
    assert Counter(final.values()) == {"complete": 166, "partial": 7, "missing": 4, "unknown": 6}


def test_complete_zero_and_unavailable_zero_are_different(service):
    zero = metrics(service, "2026-06-15")["COVID19"]
    assert (zero.count, zero.observed_count, zero.coverage) == (0, 0, "complete")
    for day, status in (("2026-06-10", "partial"), ("2026-06-13", "unknown"), ("2026-06-20", "missing")):
        value = metrics(service, day)["COVID19"]
        assert value.count is None and value.coverage == status


def test_feed_states_are_independent(service):
    # Symptom outage is not a laboratory outage; July 12 lab audit is complete.
    values = metrics(service, "2026-07-12")
    assert values["fever"].coverage == "missing"
    assert values["COVID19"].coverage == "complete"
    assert metrics(service, "2026-06-10")["fever"].coverage == "complete"
    assert metrics(service, "2026-06-10")["COVID19"].coverage == "partial"


def test_historical_events_and_corrections_do_not_leak(service):
    before = metrics(service, "2026-06-01", "2026-06-05T06:32:59+08:00")["COVID19"]
    corrected = metrics(service, "2026-06-01", "2026-06-05T06:33:00+08:00")["COVID19"]
    closed = metrics(service, "2026-06-01", "2026-06-06T00:00:00+08:00")["COVID19"]
    assert before.count is None and before.observed_count == 0 and before.coverage == "partial"
    assert corrected.count is None and corrected.observed_count == 1 and corrected.coverage == "partial"
    assert closed.count == closed.observed_count == 1 and closed.coverage == "complete"
    opened = metrics(service, "2026-06-01", "2026-06-01T12:00:00+08:00")["COVID19"]
    assert opened.coverage == "unknown" and opened.count is None


def test_absent_supplement_never_infers_completeness(data, tmp_path):
    assert load_coverage(data, tmp_path) is None
    service = SurveillanceService(SurveillanceRepository(data))
    assert metrics(service, "2026-06-01")["COVID19"].count is None


def test_corrupt_and_wrong_population_coverage_is_rejected(data, coverage, tmp_path):
    for name, content in supplement_files(coverage).items():
        (tmp_path / name).write_bytes(content)
    path = tmp_path / "laboratory_feed.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="checksum"):
        load_coverage(data, tmp_path)
    payload = coverage.model_dump(mode="json")
    payload["manifest"]["source_dataset_id"] = "another-population"
    with pytest.raises(ValueError, match="exact source"):
        validate_coverage(LaboratoryCoverageSupplement.model_validate(payload), data)


def test_premature_complete_assertion_is_rejected(data, coverage):
    payload = coverage.model_dump(mode="json")
    first_complete = next(row for row in payload["events"] if row["status"] == "complete")
    first_complete["available_at"] = "2026-06-04T00:00:00+08:00"
    with pytest.raises(ValueError, match="five-day"):
        validate_coverage(LaboratoryCoverageSupplement.model_validate(payload), data)


def test_laboratory_averages_and_comparisons_require_seven_complete_days(service):
    response = service.trends(SurveillanceQuery(start_date="2026-06-07", end_date="2026-06-10", rolling_window=7), "test")
    first, last = response.data.points[0], response.data.points[-1]
    average = {row.metric_id: row for row in first.rolling_averages}["COVID19"]
    assert average.value is not None and average.complete_days == 7
    average = {row.metric_id: row for row in last.rolling_averages}["COVID19"]
    assert average.value is None and average.complete_days == 6
    current = service.summary(SurveillanceQuery(start_date="2026-06-10", end_date="2026-06-10"), "test")
    lab = next(row for row in current.data.snapshot.metrics if row.metric_id == "COVID19")
    assert lab.previous_day.status == "unavailable"
