"""Explicit linked patient cohorts. No daily-count joins, predictions or record writes."""
import logging
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from schemas.surveillance import PATHOGENS, Encounter, LaboratoryResult, SurveillanceQuery
from schemas.surveillance_outcomes import (
    CohortCount, CohortFraction, CohortSankey, OutcomeCount, OutcomesData, OutcomesFilters,
    OutcomesMeta, OutcomesQuality, OutcomesResponse, PathogenOutcome, SankeyLink, SankeyNode,
)
from services.surveillance_coverage import coverage_as_of
from services.surveillance_service import SurveillanceService, dates_between
from services.surveillance_validation import assess_ili, current_self_symptom

logger = logging.getLogger('germ_lab.surveillance.outcomes')
OUTCOMES = {
    'covid19_only': 'COVID-19 only', 'influenza_a_only': 'Influenza A only',
    'influenza_b_only': 'Influenza B only', 'multiple_pathogens': 'Multiple pathogens detected',
    'negative_all_three': 'Negative for all three targets',
    'incomplete_testing': 'Incomplete or indeterminate testing', 'pending_only': 'Pending only',
    'untested': 'Untested (ascertainment unavailable)', 'unknown_unavailable': 'Unknown or unavailable',
    'linkage_excluded': 'Linkage excluded',
}
STAGES = {'assessable_follow_up': 'Mature / assessable follow-up',
          'incomplete_follow_up': 'Incomplete follow-up', 'linkage_excluded': 'Linkage excluded'}
ONLY = dict(zip(PATHOGENS, ('covid19_only', 'influenza_a_only', 'influenza_b_only')))
DEFINITIONS = {
    'index': 'Earliest qualifying encounter within the requested inclusive visit-date range per patient; timestamp then encounter ID breaks ties. Only explicit encounter and patient relationships are joined.',
    'window': 'Experimental [index visit instant, index visit instant + 168 elapsed hours), UTC comparisons. Collection at the start qualifies; at the end does not. Follow-up is not truncated at the index-range end.',
    'mature': 'Window closed at as_of, every touched collection date explicitly complete at as_of, and usable linkage. Does not imply a finalized three-target panel. Mature + incomplete follow-up + linkage-excluded equals observed cohort.',
    'revision': 'Highest revision per logical result available by as_of. Late reports can count for specimens collected within the window. Different specimens deduplicate by patient and target; any visible definitive positive wins over a different-result negative.',
    'precedence': 'Linkage excluded; unavailable follow-up; no visible eligible evidence (unknown); multiple positive targets; pending only; unresolved or incomplete target testing; single target only; all three negative.',
    'untested': 'Unavailable: collected-result completeness is not a complete order inventory or explicit no-testing ascertainment. Missing rows never prove untested.',
    'whole_cohort_proportion': 'Classification observed_count / all observed index patients, including unavailable and excluded patients. Conditional observed-cohort accounting, not a conversion probability. Zero denominator gives null.',
    'positivity': 'Observed distinct patients with a definitive positive for this target / observed distinct patients with a definitive positive or negative for this target. Latest visible revisions; repeat specimens count once. Not laboratory-item positivity or a whole-cohort proportion.',
    'complete_count': 'Complete cohort counts require complete index-feed scope. Complete pathogen-positive counts also require assessable follow-up for every patient and no linkage exclusions. Observed evidence is retained separately.',
}


@dataclass
class PatientAnalysis:
    encounter: Encounter
    window_end: datetime
    time_closed: bool
    coverage: list
    stage: str
    outcome: str
    reason: str
    results: list[LaboratoryResult]
    positives: set[str]
    finalized_targets: set[str]
    ignored_other_encounter: int
    ignored_outside_window: int
    linkage_errors: list[LaboratoryResult]


def fraction(numerator, denominator, denominator_id='observed_index_cohort'):
    return CohortFraction(numerator=numerator, denominator=denominator,
                          value=numerator / denominator if numerator is not None and denominator else None,
                          denominator_id=denominator_id)


def classify_testing(rows):
    """Classify only visible, eligible, linked evidence after follow-up checks."""
    positives = {r.pathogen_id for r in rows if r.status in ('final', 'corrected') and r.value == 'positive'}
    finalized = {r.pathogen_id for r in rows if r.status in ('final', 'corrected') and r.value in ('positive', 'negative')}
    if not rows:
        return 'unknown_unavailable', 'No visible eligible testing; order-inventory ascertainment unavailable.', positives, finalized
    if len(positives) >= 2:
        return 'multiple_pathogens', 'At least two targets detected in eligible specimens; not necessarily the same specimen.', positives, finalized
    if all(r.status == 'pending' for r in rows):
        return 'pending_only', 'All visible eligible specimen/order evidence is pending.', positives, finalized
    unresolved = any(r.collected_at is None or r.status not in ('final', 'corrected')
                     or r.value == 'indeterminate' for r in rows)
    if unresolved or finalized != set(PATHOGENS):
        return 'incomplete_testing', 'Unresolved evidence or fewer than three definitively evaluated targets.', positives, finalized
    if positives:
        return ONLY[next(iter(positives))], 'One detected target; the other two negative with no unresolved item.', positives, finalized
    return 'negative_all_three', 'All three targets definitively negative; no unresolved item.', positives, finalized


class SurveillanceOutcomesService:
    def __init__(self, repository):
        self.repository = repository
        self.manifest = repository.dataset.manifest
        self.zone = ZoneInfo(self.manifest.reporting_timezone)

    def resolve_query(self, query):
        # Reuse existing range/as_of validation without changing daily aggregation rules.
        resolved = SurveillanceService(self.repository).resolve_query(SurveillanceQuery(
            start_date=query.start_date, end_date=query.end_date, visit_type=query.visit_type, as_of=query.as_of))
        return OutcomesFilters(selection=query.selection, start_date=resolved.start_date, end_date=resolved.end_date,
                               visit_type=resolved.visit_type, as_of=resolved.as_of)

    def select_indices(self, filters):
        indices = {}
        for encounter in sorted(self.repository.dataset.encounters, key=lambda row: (row.visited_at, row.encounter_id)):
            if (encounter.visited_at > filters.as_of or encounter.patient_id in indices
                    or not filters.start_date <= encounter.visited_at.astimezone(self.zone).date() <= filters.end_date
                    or filters.visit_type and encounter.visit_type != filters.visit_type):
                continue
            symptoms = [row for row in self.repository.symptoms_by_encounter[encounter.encounter_id]
                        if row.patient_id == encounter.patient_id and row.observed_at <= filters.as_of]
            qualifying = [row for row in symptoms if current_self_symptom(row)]
            if filters.selection == 'ili':
                measured = encounter
                if encounter.temperature_measured_at and encounter.temperature_measured_at > filters.as_of:
                    measured = encounter.model_copy(update={'measured_temp_c': None, 'temperature_measured_at': None})
                eligible = assess_ili(measured, symptoms, self.manifest.reporting_timezone) == 'met'
            else:
                eligible = any(filters.selection == 'total_symptomatic' or row.symptom_id == filters.selection for row in qualifying)
            if eligible:
                indices[encounter.patient_id] = encounter
        return indices

    def collection_coverage(self, begin, end, cutoff):
        days = dates_between(begin.astimezone(self.zone).date(), (end - timedelta(microseconds=1)).astimezone(self.zone).date())
        coverage = []
        for day in days:
            event = coverage_as_of(self.repository.laboratory_coverage_by_day, day, cutoff)
            coverage.append({'date': day.isoformat(), 'status': event.status if event else 'unknown',
                             'available_at': event.available_at.isoformat() if event else None})
        return coverage

    def inspect(self, query):
        """Return synthetic row-level audit evidence for reconciliation, not a patient-risk API."""
        filters = self.resolve_query(query)
        indices = self.select_indices(filters)
        latest = self.repository.results_as_of(filters.as_of)
        by_encounter, by_patient = defaultdict(list), defaultdict(list)
        for row in latest:
            by_encounter[row.encounter_id].append(row)
            by_patient[row.patient_id].append(row)
        analyses = []
        for patient, index in indices.items():
            begin = index.visited_at.astimezone(timezone.utc)
            end = begin + timedelta(hours=168)
            coverage = self.collection_coverage(begin, end, filters.as_of)
            time_closed = end <= filters.as_of
            rows, errors, outside = [], [], 0
            # Patient index is used only to detect broken links, never to infer an episode.
            candidates = {r.result_id: r for r in [*by_encounter[index.encounter_id], *by_patient[patient]]}
            for row in candidates.values():
                instant = row.collected_at if row.collected_at is not None else row.ordered_at
                in_window = begin <= instant < end
                linked_encounter = self.repository.encounters_by_id.get(row.encounter_id)
                broken = linked_encounter is None or linked_encounter.patient_id != row.patient_id
                if in_window and broken:
                    errors.append(row)
                elif row.encounter_id == index.encounter_id and row.patient_id == patient:
                    if in_window:
                        rows.append(row)
                    else:
                        outside += 1
            other = sum(r.encounter_id != index.encounter_id and r.encounter_id in self.repository.encounters_by_id
                        and self.repository.encounters_by_id[r.encounter_id].patient_id == patient for r in by_patient[patient])
            outcome, reason, positives, finalized = classify_testing(rows)
            if errors:
                stage, outcome, reason = 'linkage_excluded', 'linkage_excluded', 'Invalid explicit laboratory relationship; patient quarantined.'
                positives, finalized = set(), set()
            elif not time_closed or any(day['status'] != 'complete' for day in coverage):
                stage, outcome, reason = 'incomplete_follow_up', 'unknown_unavailable', 'Window not closed or collection-feed coverage not complete at as_of.'
            else:
                stage = 'assessable_follow_up'
            analyses.append(PatientAnalysis(index, end, time_closed, coverage, stage, outcome, reason,
                                            rows, positives, finalized, other, outside, errors))
        # Closed reporting days and independent symptom-feed assertions are required.
        complete = all(self.repository.symptom_coverage.get(day) is not None
                       and self.repository.symptom_coverage[day].status == 'complete'
                       and datetime.combine(day + timedelta(days=1), time(), self.zone) <= filters.as_of
                       for day in dates_between(filters.start_date, filters.end_date))
        return filters, analyses, complete

    def outcomes(self, query, request_id):
        logger.info('stage=linked_cohort status=start request_id=%s selection=%s', request_id, query.selection)
        filters, patients, complete = self.inspect(query)
        total = len(patients)
        stages = Counter(row.stage for row in patients)
        counts = Counter(row.outcome for row in patients)
        count = lambda observed: CohortCount(count=observed if complete else None, observed_count=observed)
        outcome_counts = [OutcomeCount(outcome_id=key, label=label,
            count=counts[key] if complete and key != 'untested' else None, observed_count=counts[key],
            ascertainment='unavailable' if key == 'untested' else 'observed_classification',
            whole_cohort_proportion=fraction(None if key == 'untested' else counts[key], total))
            for key, label in OUTCOMES.items()]
        positives_complete = complete and stages['assessable_follow_up'] == total
        pathogens = []
        for target in PATHOGENS:
            numerator = sum(target in row.positives for row in patients)
            denominator = sum(target in row.finalized_targets for row in patients)
            pathogens.append(PathogenOutcome(pathogen_id=target, count=numerator if positives_complete else None,
                observed_count=numerator, whole_cohort_observed_positive_proportion=fraction(numerator, total),
                observed_finalized_patient_positivity=fraction(numerator, denominator, 'observed_finalized_tested_patients')))
        nodes = [SankeyNode(id='cohort', label='Observed index cohort', layer='cohort', observed_count=total)]
        nodes += [SankeyNode(id='follow_up:' + key, label=label, layer='follow_up', observed_count=stages[key]) for key, label in STAGES.items()]
        nodes += [SankeyNode(id='outcome:' + key, label=label, layer='outcome', observed_count=counts[key]) for key, label in OUTCOMES.items()]
        links = [SankeyLink(source='cohort', target='follow_up:' + key, value=stages[key]) for key in STAGES]
        flows = Counter((row.stage, row.outcome) for row in patients)
        links += [SankeyLink(source='follow_up:' + stage, target='outcome:' + outcome, value=value)
                  for (stage, outcome), value in sorted(flows.items())]
        # Enforce accounting before emitting the declared conservation flags.
        if sum(stages.values()) != total or sum(counts.values()) != total:
            raise ValueError('Linked cohort partition conservation failed.')
        for node in nodes:
            incoming = sum(link.value for link in links if link.target == node.id)
            outgoing = sum(link.value for link in links if link.source == node.id)
            if (node.layer != 'cohort' and incoming != node.observed_count
                    or node.layer != 'outcome' and outgoing != node.observed_count):
                raise ValueError('Linked cohort Sankey conservation failed.')
        warnings = [
            'Experimental 168-hour specimen window, not a clinical standard. Descriptive synthetic linked-cohort analysis only; no individual risk or conversion probability.',
            'Collected-result coverage does not verify a complete order inventory. Untested ascertainment is unavailable; no visible testing is unknown, never negative or confirmed untested.',
            'Whole-cohort fractions use all observed index patients, including unavailable follow-up and linkage exclusions. They do not estimate hospital-population outcomes.',
            'Finalized-patient positivity uses only observed definitive-tested patients for each target; its denominator differs from the whole cohort and excludes indeterminate-only/pending-only patients.',
            'Historical symptoms use observed_at as an availability proxy; symptom ingestion and revision histories are unavailable. ILI retains the existing experimental eligibility definition.',
            'Multiple pathogens means detection within one linked index window; it does not establish simultaneous infection or a causal symptom-to-diagnosis relationship.',
        ]
        if not complete:
            warnings.append('Index-feed scope is incomplete or not closed at as_of: complete cohort counts are null; observed cohort evidence remains accounted for.')
        if stages['incomplete_follow_up']:
            warnings.append('Some follow-up windows are not closed or lack complete collection-feed coverage. They remain in the cohort as unknown/unavailable outcomes.')
        if stages['linkage_excluded']:
            warnings.append('Invalid explicit laboratory relationships were quarantined; excluded patients remain in cohort accounting.')
        quality = OutcomesQuality(index_feed_complete=complete,
            time_closed_patients=sum(row.time_closed for row in patients),
            patients_with_incomplete_collection_coverage=sum(any(day['status'] != 'complete' for day in row.coverage) for row in patients),
            patients_without_visible_eligible_testing=sum(not row.results for row in patients),
            ignored_other_encounter_result_items=sum(row.ignored_other_encounter for row in patients),
            ignored_outside_window_result_items=sum(row.ignored_outside_window for row in patients))
        response = OutcomesResponse(meta=OutcomesMeta(dataset_id=self.manifest.dataset_id, snapshot_at=self.manifest.snapshot_at,
            laboratory_coverage_version=self.repository.laboratory_coverage.manifest.coverage_version if self.repository.laboratory_coverage else None,
            reporting_timezone=self.manifest.reporting_timezone, request_id=request_id, filters=filters,
            definitions=DEFINITIONS, warnings=warnings), data=OutcomesData(total_cohort_patients=count(total),
            mature_cohort_patients=count(stages['assessable_follow_up']), incomplete_follow_up_patients=count(stages['incomplete_follow_up']),
            linkage_excluded_patients=count(stages['linkage_excluded']), outcomes=outcome_counts,
            pathogen_positive_patients=pathogens, quality=quality, sankey=CohortSankey(nodes=nodes, links=links)))
        logger.info('stage=linked_cohort status=complete request_id=%s observed_cohort=%s assessable=%s incomplete=%s linkage_excluded=%s',
                    request_id, total, stages['assessable_follow_up'], stages['incomplete_follow_up'], stages['linkage_excluded'])
        return response
