"""Validated source-snapshot series and explicitly observed notification evidence."""
from collections import defaultdict
from zoneinfo import ZoneInfo
from research.surveillance.analysis import research_days, series_catalog, rolling_mean, describe
from .statistics import difference


def prepare(repository):
    manifest = repository.dataset.manifest
    rows = research_days(repository, manifest.period_start, manifest.period_end, manifest.snapshot_at)
    dates = [r['date'] for r in rows]
    catalog = series_catalog(rows)
    series = {}
    for key, entry in catalog.items():
        if key.startswith('symptom.') or key.startswith('laboratory.') and key.rsplit('.',1)[-1] in ('positive_patients','test_positivity','definitive_items'):
            values = entry['values']
            series[key] = {'label': entry['label'], 'unit': entry['unit'], 'date_basis': 'visit' if key.startswith('symptom.') else 'specimen_collection',
                'weekday': entry['day_of_week'], 'modes': {'raw': values, 'trailing7': rolling_mean(values), 'difference1': difference(dates,values)}}
    grouped = defaultdict(list)
    for row in repository.dataset.laboratory_results:
        if row.available_at <= manifest.snapshot_at:
            grouped[row.result_id].append(row)
    notifications = []
    for history in grouped.values():
        final = sorted((r for r in history if r.status in ('final','corrected')), key=lambda r:r.revision)
        if not final:
            continue
        first = final[0]
        notifications.append({'result_id': first.result_id, 'result_record_id': first.result_record_id,
            'patient_id': first.patient_id, 'encounter_id': first.encounter_id, 'pathogen': first.pathogen_id,
            'collection_date': first.collected_at.astimezone(ZoneInfo(manifest.reporting_timezone)).date().isoformat(),
            'availability_date': first.available_at.astimezone(ZoneInfo(manifest.reporting_timezone)).date().isoformat(),
            'value': first.value, 'delay_hours': (first.available_at-first.collected_at).total_seconds()/3600,
            'revisions': [{'record_id':r.result_record_id,'revision':r.revision,'value':r.value,'available_at':r.available_at.isoformat()} for r in final]})
    evidence = {}
    for target in ('COVID19','FLU_A','FLU_B'):
        values = [sum(r['pathogen']==target and r['availability_date']==d and r['value']=='positive' for r in notifications) for d in dates]
        key = 'notification.'+target+'.first_positive_items'
        evidence[key] = {'label': target+' first-positive notification items OBSERVED ONLY', 'unit':'observed target-result items', 'date_basis':'first_finalized_availability',
            'complete_values': [None]*len(dates), 'coverage':'unknown', 'modes':{'raw':values,'trailing7':rolling_mean(values),'difference1':difference(dates,values)}}
    return rows, dates, series, evidence, {'synthetic':True, 'events':notifications, 'first_finalized_delay_hours':describe([r['delay_hours'] for r in notifications]),
        'right_edge_notifications_outside_visit_period':sum(r['availability_date'] > dates[-1] for r in notifications),
        'semantics':'Observed first-finalized positive target-result items, not complete patient totals; later corrections do not rewrite the first notification. No verified availability-feed coverage.'}
