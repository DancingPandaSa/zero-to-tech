"""One patient-set aggregation pipeline shared by the three read-only endpoints.

No clinical inference, extractor invocation, record writes or cohort conversions.
Symptom coverage and separate versioned lab-feed audit events are resolved independently.
"""

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from errors import ApiError
from repositories.surveillance_repository import SurveillanceRepository
from schemas.surveillance import (
    PATHOGENS, SYMPTOMS, DailySnapshot, DayQuality, FeedCoverage, LaboratoryContext,
    MetricDefinition, MetricValue, PeriodSummary, PreviousDayComparison, ResolvedSurveillanceQuery,
    RollingAverage, SnapshotMetric, SummaryData, SummaryResponse, SurveillanceMeta,
    SurveillanceQuery, SymptomsData, SymptomsResponse, TrendPoint, TrendsData, TrendsResponse,
)
from services.surveillance_validation import assess_ili, current_self_symptom
from services.surveillance_coverage import coverage_as_of

logger = logging.getLogger("germ_lab.surveillance.service")
ALL_METRICS = (*SYMPTOMS, "total_symptomatic", "ili", *PATHOGENS)
LABELS = {"fever": "Fever", "cough": "Cough", "sore_throat": "Sore throat", "runny_nose": "Runny nose",
          "headache": "Headache", "fatigue": "Fatigue", "shortness_of_breath": "Shortness of breath",
          "total_symptomatic": "Total symptomatic patients", "ili": "Influenza-like illness (ILI)",
          "COVID19": "COVID-19 positive patients", "FLU_A": "Influenza A positive patients", "FLU_B": "Influenza B positive patients"}


def dates_between(start, end):
    for offset in range((end - start).days + 1):
        yield start + timedelta(days=offset)


@dataclass
class Aggregation:
    filters: ResolvedSurveillanceQuery
    patients: dict
    quality: dict
    laboratory_context: LaboratoryContext


class SurveillanceService:
    def __init__(self, repository: SurveillanceRepository):
        self.repository = repository
        self.manifest = repository.dataset.manifest
        self.zone = ZoneInfo(self.manifest.reporting_timezone)

    def resolve_query(self, query: SurveillanceQuery) -> ResolvedSurveillanceQuery:
        start = query.start_date or self.manifest.period_start
        end = query.end_date or self.manifest.period_end
        selected = query.selected_date or end
        cutoff = query.as_of or self.manifest.snapshot_at
        if not self.manifest.period_start <= start <= end <= self.manifest.period_end:
            raise ApiError(422, "INVALID_REQUEST", "Use an ordered, inclusive date range within the dataset visit coverage.")
        if not start <= selected <= end:
            raise ApiError(422, "INVALID_REQUEST", "selected_date must be within start_date and end_date.")
        first_instant = datetime.combine(self.manifest.period_start, time(), self.zone)
        if not first_instant <= cutoff <= self.manifest.snapshot_at:
            raise ApiError(422, "INVALID_REQUEST", "as_of must be between the start of dataset coverage and its snapshot, inclusive.")
        selection = list(SYMPTOMS) if query.symptom is None else [key for key in SYMPTOMS if key in query.symptom]
        if not selection:
            raise ApiError(422, "INVALID_REQUEST", "Select at least one supported symptom or omit symptom for all seven.")
        return ResolvedSurveillanceQuery(start_date=start, end_date=end, selected_date=selected,
                                         visit_type=query.visit_type, symptom=selection, as_of=cutoff,
                                         rolling_window=query.rolling_window)

    def _coverage(self, day: date, filters, laboratory=False) -> FeedCoverage:
        entry = self.repository.symptom_coverage.get(day)
        if entry is None:
            return FeedCoverage(status="outside_period", reason="No verified coverage outside the manifest visit period.")
        beginning = datetime.combine(day, time(), self.zone)
        if beginning > filters.as_of:
            return FeedCoverage(status="future", reason="This reporting day has not started at as_of.")
        if laboratory:
            event = coverage_as_of(self.repository.laboratory_coverage_by_day, day, filters.as_of)
            if event:
                return FeedCoverage(status=event.status, reason=event.reason)
            return FeedCoverage(status="unknown", reason="Phase 1 has no independent laboratory-feed coverage or finalization watermark; observed positive patients are incomplete evidence only.")
        if entry.status == "missing":
            return FeedCoverage(status="missing", reason=entry.note)
        if beginning + timedelta(days=1) > filters.as_of:
            return FeedCoverage(status="partial", reason="This reporting day is still open at as_of.")
        return FeedCoverage(status=entry.status, reason=entry.note)

    def aggregate(self, query: SurveillanceQuery, request_id: str) -> Aggregation:
        """Join explicit keys, filter visible records, then accumulate distinct patient sets."""
        filters = self.resolve_query(query)
        # Previous-day comparison always needs one day; rolling averages need six.
        start = filters.start_date - timedelta(days=6 if filters.rolling_window == 7 else 1)
        day_range = list(dates_between(start, filters.end_date))
        patients = {day: {key: set() for key in ALL_METRICS} for day in day_range}
        encounters_by_day = defaultdict(list)
        ili_states = defaultdict(lambda: defaultdict(set))
        visible_encounters = {}
        logger.info("stage=aggregate_surveillance status=start request_id=%s start=%s end=%s as_of=%s",
                    request_id, filters.start_date, filters.end_date, filters.as_of.isoformat())
        for encounter in self.repository.dataset.encounters:
            if encounter.visited_at > filters.as_of or (filters.visit_type and encounter.visit_type != filters.visit_type):
                continue
            visible_encounters[encounter.encounter_id] = encounter
            day = encounter.visited_at.astimezone(self.zone).date()
            if day not in patients:
                continue
            encounters_by_day[day].append(encounter)
            observations = [row for row in self.repository.symptoms_by_encounter[encounter.encounter_id]
                            if row.observed_at <= filters.as_of]
            for row in observations:
                if current_self_symptom(row):
                    patients[day][row.symptom_id].add(row.patient_id)
                    patients[day]["total_symptomatic"].add(row.patient_id)
            # Do not expose a measurement that had not been made at the historical cutoff.
            ili_encounter = encounter
            if encounter.temperature_measured_at and encounter.temperature_measured_at > filters.as_of:
                ili_encounter = encounter.model_copy(update={"measured_temp_c": None, "temperature_measured_at": None})
            state = assess_ili(ili_encounter, observations)
            ili_states[day][encounter.patient_id].add(state)
            if state == "met":
                patients[day]["ili"].add(encounter.patient_id)

        latest = [row for row in self.repository.results_as_of(filters.as_of) if row.encounter_id in visible_encounters]
        for row in latest:
            if row.status not in ("final", "corrected") or row.value != "positive" or row.collected_at is None:
                continue
            day = row.collected_at.astimezone(self.zone).date()
            if day in patients:
                patients[day][row.pathogen_id].add(row.patient_id)

        quality = {}
        for day in day_range:
            encounters = encounters_by_day[day]
            quality[day] = DayQuality(
                symptom_feed=self._coverage(day, filters), laboratory_feed=self._coverage(day, filters, laboratory=True),
                observed_encounters=len(encounters), observed_patients=len({row.patient_id for row in encounters}),
                patients_with_complete_assessment=len({row.patient_id for row in encounters if row.assessment_status == "complete"
                    and all(item.observed_at <= filters.as_of for item in self.repository.symptoms_by_encounter[row.encounter_id])}),
                patients_with_incomplete_assessment=len({row.patient_id for row in encounters if row.assessment_status != "complete"
                    or any(item.observed_at > filters.as_of for item in self.repository.symptoms_by_encounter[row.encounter_id])}),
                ili_insufficient_patients=sum("met" not in states and "insufficient_information" in states
                                              for states in ili_states[day].values()))

        range_encounters = {key for key, row in visible_encounters.items()
                            if filters.start_date <= row.visited_at.astimezone(self.zone).date() <= filters.end_date}
        context_rows = [row for row in latest if row.encounter_id in range_encounters]
        context = LaboratoryContext(pending=sum(row.status == "pending" for row in context_rows),
                                    cancelled=sum(row.status == "cancelled" for row in context_rows),
                                    indeterminate=sum(row.value == "indeterminate" for row in context_rows),
                                    uncollected=sum(row.collected_at is None for row in context_rows),
                                    observed_encounters_without_visible_orders=len(range_encounters - {row.encounter_id for row in context_rows}))
        logger.info("stage=aggregate_surveillance status=complete request_id=%s visible_encounters=%s visible_logical_results=%s days=%s",
                    request_id, len(visible_encounters), len(latest), len(day_range))
        return Aggregation(filters, patients, quality, context)

    @staticmethod
    def _metric_ids(filters):
        return [*filters.symptom, "total_symptomatic", "ili", *PATHOGENS]

    @staticmethod
    def _value(aggregation, day, metric):
        quality = aggregation.quality[day]
        coverage = quality.laboratory_feed if metric in PATHOGENS else quality.symptom_feed
        observed = len(aggregation.patients[day][metric])
        return MetricValue(metric_id=metric, count=observed if coverage.status == "complete" else None,
                           observed_count=observed, coverage=coverage.status)

    def _snapshot(self, aggregation):
        day = aggregation.filters.selected_date
        previous = day - timedelta(days=1)
        metrics = []
        for key in self._metric_ids(aggregation.filters):
            current = self._value(aggregation, day, key)
            prior = self._value(aggregation, previous, key)
            comparable = current.count is not None and prior.count is not None
            delta = current.count - prior.count if comparable else None
            status = "unavailable" if not comparable else "zero_baseline" if prior.count == 0 else "available"
            comparison = PreviousDayComparison(date=previous, count=prior.count, observed_count=prior.observed_count,
                                               status=status, delta=delta,
                                               percent_change=delta / prior.count * 100 if comparable and prior.count else None)
            metrics.append(SnapshotMetric(**current.model_dump(), previous_day=comparison))
        return DailySnapshot(date=day, metrics=metrics, quality=aggregation.quality[day])

    def _meta(self, aggregation, request_id):
        definitions = []
        for key in self._metric_ids(aggregation.filters):
            rule = ("Distinct patients with a current, present, self symptom on the visit date." if key in SYMPTOMS else
                    "Union of patients with any of the seven tracked current/self/present symptoms; symptom selection does not change this union." if key == "total_symptomatic" else
                    "Distinct patients with any qualifying ILI encounter that day; all criteria must hold in the same encounter." if key == "ili" else
                    "Distinct patients with a finalized positive specimen for this pathogen on collection date, using the latest available revision. Not newly acquired infections.")
            definitions.append(MetricDefinition(metric_id=key, label=LABELS[key],
                                                date_basis="specimen_collection" if key in PATHOGENS else "visit",
                                                counting_rule=rule))
        return SurveillanceMeta(dataset_id=self.manifest.dataset_id, metric_version=self.manifest.metric_version,
                                laboratory_coverage_version=self.repository.laboratory_coverage.manifest.coverage_version if self.repository.laboratory_coverage else None,
                                reporting_timezone=self.manifest.reporting_timezone, snapshot_at=self.manifest.snapshot_at,
                                request_id=request_id, filters=aggregation.filters, definitions=definitions,
                                warnings=[
                                    self.manifest.population_note,
                                    "Laboratory completeness uses independent simulated feed-audit events known at as_of. If metadata is absent, coverage remains unknown. Partial/missing/unknown counts are null; observed_count is evidence only. Complete does not mean all patients were tested.",
                                    "Symptom feed completeness is distinct from assessment completeness. Unknown/missing assessments are not negative findings; counts describe documented symptoms.",
                                    "Symptom histories have observation times but no revision/availability histories. Historical symptoms use observed_at as a visibility proxy; they do not reconstruct a verified ingestion snapshot.",
                                    "ARI and episode onset are encounter fields; historical temperature is hidden until measured. Complete/incomplete assessment patient groups can overlap across visits.",
                                    "Days with incomplete coverage have count=null and retain observed_count; missing-feed days are not true zeros.",
                                    "All metrics are counts of patients without denominators. No positivity, conversion, prediction or new-infection rate is returned.",
                                ])

    def summary(self, query: SurveillanceQuery, request_id: str) -> SummaryResponse:
        aggregation = self.aggregate(query, request_id)
        period_metrics = []
        days = list(dates_between(aggregation.filters.start_date, aggregation.filters.end_date))
        for key in self._metric_ids(aggregation.filters):
            identifiers = set().union(*(aggregation.patients[day][key] for day in days))
            statuses = {self._value(aggregation, day, key).coverage for day in days}
            coverage = next(status for status in ("missing", "future", "outside_period", "unknown", "partial", "complete") if status in statuses)
            period_metrics.append(MetricValue(metric_id=key, count=len(identifiers) if statuses == {"complete"} else None,
                                             observed_count=len(identifiers), coverage=coverage))
        return SummaryResponse(meta=self._meta(aggregation, request_id),
                               data=SummaryData(snapshot=self._snapshot(aggregation),
                                                period_unique_patients=PeriodSummary(metrics=period_metrics),
                                                laboratory_context=aggregation.laboratory_context))

    def trends(self, query: SurveillanceQuery, request_id: str) -> TrendsResponse:
        aggregation = self.aggregate(query, request_id)
        points = []
        for day in dates_between(aggregation.filters.start_date, aggregation.filters.end_date):
            metrics, averages = [], []
            for key in self._metric_ids(aggregation.filters):
                metrics.append(self._value(aggregation, day, key))
                if aggregation.filters.rolling_window == 7:
                    counts = [self._value(aggregation, day - timedelta(days=offset), key).count for offset in range(7)]
                    complete = sum(value is not None for value in counts)
                    averages.append(RollingAverage(metric_id=key, complete_days=complete,
                                                   value=sum(counts) / 7 if complete == 7 else None))
            quality = aggregation.quality[day]
            points.append(TrendPoint(date=day, metrics=metrics, rolling_averages=averages,
                                     symptom_feed=quality.symptom_feed, laboratory_feed=quality.laboratory_feed))
        return TrendsResponse(meta=self._meta(aggregation, request_id), data=TrendsData(points=points))

    def symptoms(self, query: SurveillanceQuery, request_id: str) -> SymptomsResponse:
        aggregation = self.aggregate(query, request_id)
        snapshot = self._snapshot(aggregation)
        by_id = {row.metric_id: row for row in snapshot.metrics}
        return SymptomsResponse(meta=self._meta(aggregation, request_id), data=SymptomsData(
            selected_date=snapshot.date, distribution=[by_id[key] for key in aggregation.filters.symptom],
            total_symptomatic=by_id["total_symptomatic"], ili=by_id["ili"], quality=snapshot.quality))
