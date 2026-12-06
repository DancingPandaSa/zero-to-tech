"""Phase 1 synthetic data contracts; not HTTP response schemas or medical rules.

Grains: one encounter, one canonical symptom per encounter, one lab-result revision.
All identifiers belong to Symptom Watch, never to Virus Tracker or Detective requests.
"""

from datetime import date
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

PatientId = Annotated[str, Field(pattern=r"^SYN-SW-P\d{4}$")]
EncounterId = Annotated[str, Field(pattern=r"^SYN-SW-E\d{4}$")]
SymptomId = Literal[
    "fever", "cough", "sore_throat", "runny_nose", "headache", "fatigue", "shortness_of_breath"
]
SYMPTOMS = tuple(SymptomId.__args__)
PathogenId = Literal["COVID19", "FLU_A", "FLU_B"]
PATHOGENS = tuple(PathogenId.__args__)


class DataRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Encounter(DataRecord):
    encounter_id: EncounterId
    patient_id: PatientId
    visited_at: AwareDatetime
    visit_type: Literal["outpatient", "emergency", "inpatient"]
    facility_id: Literal["SYN-SW-HOSPITAL"]
    department_id: Literal["medicine", "emergency", "respiratory"]
    assessment_status: Literal["complete", "partial", "missing"]
    measured_temp_c: float | None = Field(ge=30, le=45)
    temperature_measured_at: AwareDatetime | None
    acute_respiratory_illness: Literal["present", "absent", "unknown"]
    respiratory_onset_date: date | None

    @model_validator(mode="after")
    def temperature_pair(self):
        if (self.measured_temp_c is None) != (self.temperature_measured_at is None):
            raise ValueError("Temperature value and measurement timestamp must be present together.")
        return self


class SymptomRecord(DataRecord):
    symptom_record_id: Annotated[str, Field(pattern=r"^SYN-SW-S\d{5}$")]
    encounter_id: EncounterId
    patient_id: PatientId
    symptom_id: SymptomId
    status: Literal["present", "absent", "uncertain", "unknown"]
    experiencer: Literal["self", "family", "other"]
    temporality: Literal["current", "past", "resolved"]
    observed_at: AwareDatetime
    onset_date: date | None
    onset_precision: Literal["day", "unknown"]
    source_type: Literal["structured_synthetic"]

    @model_validator(mode="after")
    def onset_pair(self):
        if (self.onset_date is None) != (self.onset_precision == "unknown"):
            raise ValueError("A known onset date needs day precision; a missing onset needs unknown precision.")
        return self


class LaboratoryResult(DataRecord):
    result_record_id: Annotated[str, Field(pattern=r"^SYN-SW-R\d{5}-V\d+$")]
    result_id: Annotated[str, Field(pattern=r"^SYN-SW-R\d{5}$")]
    revision: int = Field(ge=1)
    supersedes_revision: int | None = Field(ge=1)
    encounter_id: EncounterId
    patient_id: PatientId
    order_id: Annotated[str, Field(pattern=r"^SYN-SW-O\d{4}$")]
    specimen_id: Annotated[str, Field(pattern=r"^SYN-SW-SP\d{4}$")] | None
    pathogen_id: PathogenId
    method: Literal["pcr", "rapid_antigen"]
    status: Literal["pending", "final", "corrected", "cancelled"]
    value: Literal["positive", "negative", "indeterminate"] | None
    ordered_at: AwareDatetime
    collected_at: AwareDatetime | None
    resulted_at: AwareDatetime | None
    available_at: AwareDatetime

    @model_validator(mode="after")
    def lifecycle(self):
        if self.result_record_id != f"{self.result_id}-V{self.revision}":
            raise ValueError("Result record ID must identify its logical result and revision.")
        expected = self.revision - 1 if self.revision > 1 else None
        if self.supersedes_revision != expected:
            raise ValueError("A revision must supersede the preceding revision.")
        if self.status in ("final", "corrected"):
            if self.value is None or self.resulted_at is None or self.collected_at is None:
                raise ValueError("A finalized result requires a value, collection and result timestamps.")
        elif self.value is not None or self.resulted_at is not None:
            raise ValueError("Pending/cancelled records cannot contain a finalized value or result timestamp.")
        if self.status == "corrected" and self.revision == 1:
            raise ValueError("A corrected result needs an earlier revision.")
        if (self.specimen_id is None) != (self.collected_at is None):
            raise ValueError("Specimen ID and collection timestamp must be present together.")
        timeline = [self.ordered_at, self.collected_at, self.resulted_at, self.available_at]
        known = [value for value in timeline if value is not None]
        if known != sorted(known):
            raise ValueError("Expected order <= collection <= result <= availability.")
        return self


class CoverageDay(DataRecord):
    date: date
    status: Literal["complete", "partial", "missing"]
    note: str


class FileDigest(DataRecord):
    rows: int = Field(ge=0)
    sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class DatasetManifest(DataRecord):
    dataset_id: Literal["germ-lab-symptom-watch-synthetic-v1"]
    schema_version: Literal["1.0"]
    metric_version: Literal["surveillance-demo-v1"]
    synthetic: Literal[True]
    seed: int
    reporting_timezone: Literal["Asia/Taipei"]
    period_start: date
    period_end: date
    snapshot_at: AwareDatetime
    patient_count: int = Field(ge=1)
    encounter_count: int = Field(ge=1)
    generator: Literal["scripts.generate_surveillance"]
    population_note: str
    symptom_ids: list[SymptomId]
    pathogen_ids: list[PathogenId]
    coverage: list[CoverageDay]
    files: dict[str, FileDigest]
    ili_definition: str
    future_follow_up: str


class SurveillanceDataset(DataRecord):
    manifest: DatasetManifest
    encounters: list[Encounter]
    symptoms: list[SymptomRecord]
    laboratory_results: list[LaboratoryResult]


# Phase 2 HTTP contracts. Phase 1 source-record definitions above are unchanged.
VisitType = Literal["outpatient", "emergency", "inpatient"]
MetricId = Literal[
    "fever", "cough", "sore_throat", "runny_nose", "headache", "fatigue", "shortness_of_breath",
    "total_symptomatic", "ili", "COVID19", "FLU_A", "FLU_B",
]
CoverageStatus = Literal["complete", "partial", "missing", "unknown", "outside_period", "future"]


class SurveillanceQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_date: date | None = Field(None, description="Inclusive visit/collection range; defaults to manifest start.")
    end_date: date | None = Field(None, description="Inclusive range; defaults to manifest end.")
    selected_date: date | None = Field(None, description="Daily snapshot; defaults to end_date; must be inside range.")
    visit_type: VisitType | None = Field(None, description="Filter by the explicitly linked encounter setting; omit for all.")
    symptom: list[SymptomId] | None = Field(None, description="Repeat this parameter to select symptom series; omit for all seven. Total symptomatic and ILI still use all required symptoms.")
    as_of: AwareDatetime | None = Field(None, description="Aware historical cutoff, inclusive; defaults to dataset snapshot. Cannot exceed snapshot.")
    rolling_window: Literal[1, 7] = Field(1, description="1: daily counts only; 7: also trailing seven-calendar-day averages.")

    @field_validator("rolling_window", mode="before")
    @classmethod
    def parse_query_window(cls, value):
        # Query strings are text; keep the public allowed values limited to exactly 1 or 7.
        return int(value) if value in ("1", "7") else value


class ResolvedSurveillanceQuery(DataRecord):
    start_date: date
    end_date: date
    selected_date: date
    visit_type: VisitType | None
    symptom: list[SymptomId]
    as_of: AwareDatetime
    rolling_window: Literal[1, 7]


class FeedCoverage(DataRecord):
    status: CoverageStatus
    reason: str


class MetricDefinition(DataRecord):
    metric_id: MetricId
    label: str
    unit: Literal["patients"] = "patients"
    date_basis: Literal["visit", "specimen_collection"]
    counting_rule: str
    denominator: None = None  # Counts have no denominator; no conversion rates in Phase 2.


class SurveillanceMeta(DataRecord):
    dataset_id: str
    synthetic: Literal[True] = True
    schema_version: Literal["surveillance-api-v1"] = "surveillance-api-v1"
    metric_version: str
    laboratory_coverage_version: str | None = None
    reporting_timezone: Literal["Asia/Taipei"]
    snapshot_at: AwareDatetime
    request_id: str
    filters: ResolvedSurveillanceQuery
    definitions: list[MetricDefinition]
    warnings: list[str]


class MetricValue(DataRecord):
    metric_id: MetricId
    count: int | None = Field(ge=0, description="Complete count; null if coverage is not complete.")
    observed_count: int = Field(ge=0, description="Deduplicated observed patients, possibly incomplete; never a complete total when count is null.")
    coverage: CoverageStatus


class PreviousDayComparison(DataRecord):
    date: date
    count: int | None = Field(ge=0)
    observed_count: int = Field(ge=0)
    status: Literal["available", "zero_baseline", "unavailable"]
    delta: int | None
    percent_change: float | None


class SnapshotMetric(MetricValue):
    previous_day: PreviousDayComparison


class DayQuality(DataRecord):
    symptom_feed: FeedCoverage
    laboratory_feed: FeedCoverage
    observed_encounters: int = Field(ge=0)
    observed_patients: int = Field(ge=0)
    patients_with_complete_assessment: int = Field(ge=0)
    patients_with_incomplete_assessment: int = Field(ge=0)
    ili_insufficient_patients: int = Field(ge=0)


class DailySnapshot(DataRecord):
    date: date
    metrics: list[SnapshotMetric]
    quality: DayQuality


class PeriodSummary(DataRecord):
    metrics: list[MetricValue]
    counting_rule: str = "Distinct patients across the full selected period; not the sum of daily counts."


class LaboratoryContext(DataRecord):
    date_basis: Literal["order_origin_visit"] = "order_origin_visit"
    unit: Literal["logical_result_items"] = "logical_result_items"
    pending: int = Field(ge=0)
    cancelled: int = Field(ge=0)
    indeterminate: int = Field(ge=0)
    uncollected: int = Field(ge=0)
    observed_encounters_without_visible_orders: int = Field(ge=0)
    note: str = "Visible latest result items for encounters visited within the range. Uncollected items have no collection day. No visible order is not a negative result."


class SummaryData(DataRecord):
    snapshot: DailySnapshot
    period_unique_patients: PeriodSummary
    laboratory_context: LaboratoryContext


class SummaryResponse(DataRecord):
    meta: SurveillanceMeta
    data: SummaryData


class RollingAverage(DataRecord):
    metric_id: MetricId
    value: float | None
    window_days: Literal[7] = 7
    complete_days: int = Field(ge=0, le=7)


class TrendPoint(DataRecord):
    date: date
    metrics: list[MetricValue]
    rolling_averages: list[RollingAverage]
    symptom_feed: FeedCoverage
    laboratory_feed: FeedCoverage


class TrendsData(DataRecord):
    points: list[TrendPoint]


class TrendsResponse(DataRecord):
    meta: SurveillanceMeta
    data: TrendsData


class SymptomsData(DataRecord):
    selected_date: date
    distribution: list[SnapshotMetric]
    total_symptomatic: SnapshotMetric
    ili: SnapshotMetric
    quality: DayQuality


class SymptomsResponse(DataRecord):
    meta: SurveillanceMeta
    data: SymptomsData


# Additive Phase 2.1 coverage contract; original source tables and manifest stay unchanged.
class LaboratoryCoverageEvent(DataRecord):
    collection_date: date
    status: Literal["complete", "partial", "missing", "unknown"]
    available_at: AwareDatetime
    reason: str


class LaboratoryCoverageManifest(DataRecord):
    coverage_version: Literal["laboratory-feed-v1"]
    synthetic: Literal[True]
    source_dataset_id: str
    reporting_timezone: Literal["Asia/Taipei"]
    period_start: date
    period_end: date
    snapshot_at: AwareDatetime
    source_files: dict[str, FileDigest]
    event_file: Literal["laboratory_feed.json"]
    event_count: int = Field(ge=1)
    event_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    process: str


class LaboratoryCoverageSupplement(DataRecord):
    manifest: LaboratoryCoverageManifest
    events: list[LaboratoryCoverageEvent]
