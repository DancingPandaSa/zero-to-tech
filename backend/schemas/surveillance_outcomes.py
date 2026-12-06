"""Experimental observed-cohort contracts; no changes to Phase 1 or daily metrics."""
from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator
from schemas.surveillance import DataRecord, VisitType

Selection = Literal['fever', 'cough', 'sore_throat', 'runny_nose', 'headache', 'fatigue',
                    'shortness_of_breath', 'total_symptomatic', 'ili']
OutcomeId = Literal['covid19_only', 'influenza_a_only', 'influenza_b_only', 'multiple_pathogens',
                    'negative_all_three', 'incomplete_testing', 'pending_only', 'untested',
                    'unknown_unavailable', 'linkage_excluded']


class OutcomesQuery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    selection: Selection = Field(description='Required index symptom or syndrome; one earliest qualifying encounter per patient within the requested range.')
    start_date: date | None = None
    end_date: date | None = None
    visit_type: VisitType | None = None
    as_of: AwareDatetime | None = None
    follow_up_days: Literal[7] = Field(7, description='Experimental fixed 168-hour half-open specimen window, not a clinical standard.')

    @field_validator('follow_up_days', mode='before')
    @classmethod
    def parse_days(cls, value):
        return 7 if value == '7' else value


class OutcomesFilters(DataRecord):
    selection: Selection
    start_date: date
    end_date: date
    visit_type: VisitType | None
    as_of: AwareDatetime
    follow_up_days: Literal[7] = 7


class CohortCount(DataRecord):
    count: int | None = Field(ge=0)
    observed_count: int = Field(ge=0)


class CohortFraction(DataRecord):
    numerator: int | None = Field(ge=0)
    denominator: int = Field(ge=0)
    value: float | None = Field(ge=0, le=1)
    denominator_id: Literal['observed_index_cohort', 'observed_finalized_tested_patients']


class OutcomeCount(CohortCount):
    outcome_id: OutcomeId
    label: str
    whole_cohort_proportion: CohortFraction
    ascertainment: Literal['observed_classification', 'unavailable'] = 'observed_classification'


class PathogenOutcome(CohortCount):
    pathogen_id: Literal['COVID19', 'FLU_A', 'FLU_B']
    whole_cohort_observed_positive_proportion: CohortFraction
    observed_finalized_patient_positivity: CohortFraction


class SankeyNode(DataRecord):
    id: str
    label: str
    layer: Literal['cohort', 'follow_up', 'outcome']
    observed_count: int = Field(ge=0)


class SankeyLink(DataRecord):
    source: str
    target: str
    value: int = Field(ge=0)


class CohortSankey(DataRecord):
    unit: Literal['observed_patients'] = 'observed_patients'
    nodes: list[SankeyNode]
    links: list[SankeyLink]


class OutcomesQuality(DataRecord):
    index_feed_complete: bool
    laboratory_order_inventory_complete: Literal[False] = False
    time_closed_patients: int = Field(ge=0)
    patients_with_incomplete_collection_coverage: int = Field(ge=0)
    patients_without_visible_eligible_testing: int = Field(ge=0)
    ignored_other_encounter_result_items: int = Field(ge=0)
    ignored_outside_window_result_items: int = Field(ge=0)
    cohort_accounting_conserved: Literal[True] = True
    sankey_conserved: Literal[True] = True


class OutcomesMeta(DataRecord):
    schema_version: Literal['surveillance-outcomes-v1'] = 'surveillance-outcomes-v1'
    definition_version: Literal['experimental-linked-cohort-v1'] = 'experimental-linked-cohort-v1'
    synthetic: Literal[True] = True
    dataset_id: str
    snapshot_at: AwareDatetime
    laboratory_coverage_version: str | None
    reporting_timezone: str
    request_id: str
    filters: OutcomesFilters
    warnings: list[str]
    definitions: dict[str, str]


class OutcomesData(DataRecord):
    total_cohort_patients: CohortCount
    mature_cohort_patients: CohortCount
    incomplete_follow_up_patients: CohortCount
    linkage_excluded_patients: CohortCount
    outcomes: list[OutcomeCount]
    pathogen_positive_patients: list[PathogenOutcome]
    quality: OutcomesQuality
    sankey: CohortSankey


class OutcomesResponse(DataRecord):
    meta: OutcomesMeta
    data: OutcomesData
