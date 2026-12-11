"""Typed read-only research selection and versioned JSON artifact envelope."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator


class LabQuery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    series: str = Field(default='symptom.fever.patients', max_length=100)
    window: Literal[14,28,56] = 14
    multiplier: Literal[2,3] = 2
    pathogen: Literal['COVID19','FLU_A','FLU_B'] = 'COVID19'
    measure: Literal['positive_patients','test_positivity','definitive_items'] = 'positive_patients'
    date_basis: Literal['collection','availability'] = 'collection'
    method: Literal['pearson','spearman'] = 'pearson'
    mode: Literal['raw','trailing7','difference1'] = 'raw'
    lag: int = Field(default=0, ge=-14, le=14)
    scenario_id: str = Field(default='evaluation-spike', max_length=100)
    configuration_id: str = Field(default='z_w14_h2', max_length=100)


    @field_validator('window', 'multiplier', mode='before')
    @classmethod
    def parse_integer_selection(cls, value):
        return int(value) if isinstance(value, str) and value.isdigit() else value


class Provenance(BaseModel):
    artifact: str
    sha256: str


class ResearchMetadata(BaseModel):
    phase: str
    version: str
    synthetic: bool = True
    availability: Literal['available','partial'] = 'available'
    definitions: list[str]
    limitations: list[str]
    provenance: list[Provenance]


class LabResponse(BaseModel):
    schema_version: Literal['research-lab-v1'] = 'research-lab-v1'
    request_id: str
    metadata: ResearchMetadata
    data: dict[str, JsonValue]
