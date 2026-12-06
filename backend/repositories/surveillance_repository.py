"""Load and index the validated, read-only Phase 1 population; no HTTP or aggregation."""

import logging
from collections import defaultdict
from pathlib import Path

from schemas.surveillance import SurveillanceDataset
from services.surveillance_validation import DEFAULT_DIRECTORY, latest_results, load_dataset, validate_dataset
from services.surveillance_coverage import DEFAULT_COVERAGE_DIRECTORY, load_coverage, validate_coverage

logger = logging.getLogger("germ_lab.surveillance.repository")


class SurveillanceRepository:
    def __init__(self, dataset: SurveillanceDataset, laboratory_coverage=None):
        report = validate_dataset(dataset)
        if not report["passed"]:
            raise ValueError(f"stage=validate_surveillance errors={report['errors']}")
        self.dataset = dataset
        self.encounters_by_id = {row.encounter_id: row for row in dataset.encounters}
        self.symptoms_by_encounter = defaultdict(list)
        for row in dataset.symptoms:
            self.symptoms_by_encounter[row.encounter_id].append(row)
        self.symptom_coverage = {row.date: row for row in dataset.manifest.coverage}
        self.laboratory_coverage = validate_coverage(laboratory_coverage, dataset) if laboratory_coverage else None
        self.laboratory_coverage_by_day = defaultdict(list)
        if self.laboratory_coverage:
            for event in self.laboratory_coverage.events:
                self.laboratory_coverage_by_day[event.collection_date].append(event)

    @classmethod
    def load(cls, directory: Path = DEFAULT_DIRECTORY, coverage_directory: Path = DEFAULT_COVERAGE_DIRECTORY):
        logger.info("stage=load_surveillance status=start dataset=surveillance-v1")
        dataset = load_dataset(directory)
        repository = cls(dataset, load_coverage(dataset, coverage_directory))
        logger.info("stage=load_surveillance status=complete dataset=surveillance-v1 encounters=%s symptoms=%s lab_revisions=%s",
                    len(repository.dataset.encounters), len(repository.dataset.symptoms), len(repository.dataset.laboratory_results))
        return repository

    def results_as_of(self, as_of):
        return latest_results(self.dataset, as_of)
