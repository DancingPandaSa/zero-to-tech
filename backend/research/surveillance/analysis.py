"""Coverage-aware research measures and descriptive summaries, using validated sources."""
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
import statistics
from zoneinfo import ZoneInfo

from schemas.surveillance import PATHOGENS, SurveillanceQuery
from services.surveillance_service import SurveillanceService, dates_between
from services.surveillance_validation import assess_ili

SYMPTOMS = ('fever', 'cough', 'sore_throat', 'runny_nose', 'ili')
LABELS = {'fever': 'Fever', 'cough': 'Cough', 'sore_throat': 'Sore throat', 'runny_nose': 'Runny nose',
          'ili': 'ILI (prototype)', 'COVID19': 'COVID-19', 'FLU_A': 'Influenza A', 'FLU_B': 'Influenza B'}


def count_measure(observed, coverage):
    return {'value': observed if coverage == 'complete' else None, 'observed_count': observed, 'coverage': coverage}


def rate_measure(numerator, denominator, coverage):
    if numerator < 0 or denominator < numerator:
        raise ValueError('A rate requires 0 <= numerator <= denominator.')
    available = coverage == 'complete'
    return {'value': numerator / denominator if available and denominator else None,
            'numerator': numerator if available else None, 'denominator': denominator if available else None,
            'observed_numerator': numerator, 'observed_denominator': denominator,
            'missing_reason': None if available and denominator else 'zero_denominator' if available else 'incomplete_coverage'}


def rolling_mean(values, window=7):
    """Trailing calendar rows; no interpolation, missing-day deletion or shortened windows."""
    if window < 1:
        raise ValueError('The rolling window must be positive.')
    result = []
    for index in range(len(values)):
        sample = values[max(0, index-window+1):index+1]
        result.append(statistics.mean(sample) if len(sample) == window and all(v is not None for v in sample) else None)
    return result


def describe(values):
    supported = [value for value in values if value is not None]
    return {'n_total': len(values), 'n_available': len(supported), 'n_missing': len(values)-len(supported),
            'missing_proportion': (len(values)-len(supported))/len(values) if values else None,
            'mean': statistics.mean(supported) if supported else None,
            'median': statistics.median(supported) if supported else None,
            'sample_standard_deviation': statistics.stdev(supported) if len(supported) >= 2 else None,
            'minimum': min(supported) if supported else None, 'maximum': max(supported) if supported else None}


def visible_context(repository, cutoff):
    encounters = {row.encounter_id: row for row in repository.dataset.encounters if row.visited_at <= cutoff}
    symptoms = defaultdict(list)
    for row in repository.dataset.symptoms:
        if row.encounter_id in encounters and row.observed_at <= cutoff:
            symptoms[row.encounter_id].append(row)
    labs = [row for row in repository.results_as_of(cutoff) if row.encounter_id in encounters]
    return encounters, symptoms, labs


def research_days(repository, start, end, cutoff):
    """Production patient counts plus isolated research denominators and test-item measures."""
    service = SurveillanceService(repository)
    response = service.trends(SurveillanceQuery(start_date=start, end_date=end, as_of=cutoff,
        symptom=list(SYMPTOMS[:-1]), rolling_window=7), 'phase51-descriptive')
    zone = service.zone
    encounters, symptoms, labs = visible_context(repository, cutoff)
    visits, by_collection = defaultdict(list), defaultdict(list)
    for encounter in encounters.values():
        visits[encounter.visited_at.astimezone(zone).date()].append(encounter)
    for row in labs:
        if row.collected_at:
            by_collection[row.collected_at.astimezone(zone).date()].append(row)
    output = []
    for point in response.data.points:
        day = point.date
        metrics = {metric.metric_id: metric for metric in point.metrics}
        symptom_status, lab_status = point.symptom_feed.status, point.laboratory_feed.status
        visit_rows = visits[day]
        denominators = {key: set() for key in SYMPTOMS}
        insufficient = set()
        for encounter in visit_rows:
            rows = symptoms[encounter.encounter_id]
            for row in rows:
                if (row.symptom_id in denominators and row.status in ('present', 'absent')
                        and row.experiencer == 'self' and row.temporality == 'current'):
                    denominators[row.symptom_id].add(row.patient_id)
            measured = encounter
            if encounter.temperature_measured_at and encounter.temperature_measured_at > cutoff:
                measured = encounter.model_copy(update={'measured_temp_c': None, 'temperature_measured_at': None})
            state = assess_ili(measured, rows, repository.dataset.manifest.reporting_timezone)
            if state in ('met', 'not_met'):
                denominators['ili'].add(encounter.patient_id)
            else:
                insufficient.add(encounter.patient_id)
        symptom_measures = {}
        for key in SYMPTOMS:
            observed = metrics[key].observed_count
            denominator = len(denominators[key])
            if observed > denominator:
                raise ValueError(f'Symptom numerator exceeds evaluated denominator: {day} {key}')
            symptom_measures[key] = {
                'patients': count_measure(observed, symptom_status),
                'evaluated_patients': count_measure(denominator, symptom_status),
                'rate': rate_measure(observed, denominator, symptom_status)}
        laboratory = {}
        for pathogen in PATHOGENS:
            rows = [row for row in by_collection[day] if row.pathogen_id == pathogen]
            definitive = [row for row in rows if row.status in ('final', 'corrected') and row.value in ('positive', 'negative')]
            positive = [row for row in definitive if row.value == 'positive']
            laboratory[pathogen] = {
                'positive_patients': count_measure(metrics[pathogen].observed_count, lab_status),
                'collected_items': count_measure(len(rows), lab_status),
                'definitive_items': count_measure(len(definitive), lab_status),
                'positive_items': count_measure(len(positive), lab_status),
                'indeterminate_items': count_measure(sum(row.value == 'indeterminate' for row in rows), lab_status),
                'test_positivity': rate_measure(len(positive), len(definitive), lab_status)}
        output.append({'date': day.isoformat(), 'weekday': ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')[day.weekday()], 'as_of': cutoff.isoformat(),
            'symptom_coverage': symptom_status, 'laboratory_coverage': lab_status,
            'visit_patients': count_measure(len({row.patient_id for row in visit_rows}), symptom_status),
            'encounters': count_measure(len(visit_rows), symptom_status),
            'ili_insufficient_encounter_patients_observed': len(insufficient),
            'symptoms': symptom_measures, 'laboratory': laboratory,
            'unique_collected_specimens': count_measure(len({row.specimen_id for row in by_collection[day]}), lab_status)})
    return output


def series_catalog(rows):
    """Flatten measures without changing their patient, result-item or rate units."""
    result = {
        'visits.patients': {'label': 'Distinct visit patients', 'unit': 'patients', 'path': ['visit_patients'], 'values': [r['visit_patients']['value'] for r in rows]},
        'visits.encounters': {'label': 'Encounters', 'unit': 'encounters', 'path': ['encounters'], 'values': [r['encounters']['value'] for r in rows]},
        'laboratory.specimens': {'label': 'Unique collected specimens', 'unit': 'specimens', 'path': ['unique_collected_specimens'], 'values': [r['unique_collected_specimens']['value'] for r in rows]}}
    for symptom in SYMPTOMS:
        for name, unit in [('patients', 'patients'), ('rate', 'fraction')]:
            result[f'symptom.{symptom}.{name}'] = {'label': f'{LABELS[symptom]} {name}', 'unit': unit, 'path': ['symptoms', symptom, name],
                'values': [row['symptoms'][symptom][name]['value'] for row in rows]}
    for pathogen in PATHOGENS:
        for name, unit in [('positive_patients','patients'), ('collected_items','test items'),
                           ('definitive_items','test items'), ('positive_items','test items'),
                           ('indeterminate_items','test items'), ('test_positivity','fraction')]:
            result[f'laboratory.{pathogen}.{name}'] = {'label': f'{LABELS[pathogen]} {name.replace("_", " ")}', 'unit': unit, 'path': ['laboratory', pathogen, name],
                'values': [row['laboratory'][pathogen][name]['value'] for row in rows]}
    for entry in result.values():
        entry['rolling_average_7d'] = rolling_mean(entry['values'])
        reasons = Counter()
        for index, value in enumerate(entry['values']):
            if value is None:
                leaf = rows[index]
                for segment in entry['path']:
                    leaf = leaf[segment]
                reasons[leaf.get('missing_reason') or 'incomplete_coverage'] += 1
        entry['missing_reasons'] = dict(sorted(reasons.items()))
        entry['description'] = describe(entry['values'])
        entry['rolling_description'] = describe(entry['rolling_average_7d'])
        entry['day_of_week'] = {name: describe([entry['values'][i] for i,row in enumerate(rows) if row['weekday']==name])
            for name in ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')}
    return result


def historical_views(repository):
    """Collection-date evidence available at fixed, explicitly specified historical cutoffs."""
    source = repository.dataset.manifest
    zone = ZoneInfo(source.reporting_timezone)
    views = []
    for day in dates_between(source.period_start, source.period_end):
        snapshots = {}
        for lag in (1, 3, 7):
            cutoff = datetime.combine(day, time(), zone) + timedelta(days=lag)
            if cutoff > source.snapshot_at:
                snapshots[str(lag)] = {'as_of': cutoff.isoformat(), 'right_censored': True, 'data': None}
            else:
                snapshots[str(lag)] = {'as_of': cutoff.isoformat(), 'right_censored': False,
                    'data': research_days(repository, day, day, cutoff)[0]}
        views.append({'date': day.isoformat(), 'snapshots_by_days_after_day_start': snapshots})
    return views
