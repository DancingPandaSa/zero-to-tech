"""Contract for GET /api/research/covidpred: population-level results only, never a personal score."""

from pydantic import BaseModel

from schemas.common import SourceRef


class SplitInfo(BaseModel):
    n: int
    positives: int
    dates: list[str]


class AurocComparison(BaseModel):
    paper: float
    paper_ci95: list[float]
    rescored: float               # the published model file, scored by this project
    rescored_ci95: list[float]
    later_period: float           # the same file on May–November 2020 data


class OperatingPoint(BaseModel):
    paper_sensitivity: float
    paper_specificity: float
    rescored_sensitivity: float
    rescored_specificity: float


class CalibrationBin(BaseModel):
    bin: list[float]
    n: int
    mean_score: float
    observed_positive_rate: float


class SeedSpread(BaseModel):
    seeds: int
    min: float
    median: float
    max: float
    aurocs: list[float]


class CovidpredResearchSummary(BaseModel):
    generated: str
    model_label: str              # which model the calibration chart shows
    test: SplitInfo
    later_period: SplitInfo
    auroc: AurocComparison
    operating_points: list[OperatingPoint]
    calibration: list[CalibrationBin]
    reproduction_seed_spread: SeedSpread
    sources: list[SourceRef]
