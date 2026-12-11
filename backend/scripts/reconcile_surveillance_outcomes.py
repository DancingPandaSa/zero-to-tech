"""Independent JSON-to-HTTP cohort reconciliation; no aggregation-service helpers.

Run from backend/: python -m scripts.reconcile_surveillance_outcomes
Writes only new Phase 4.1 review artifacts. All identifiers are synthetic.
"""
import json
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient
from main import app

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'backend/data/surveillance'
TARGETS = ('COVID19', 'FLU_A', 'FLU_B')
ONLY = dict(zip(TARGETS, ('covid19_only', 'influenza_a_only', 'influenza_b_only')))


def dt(value):
    return datetime.fromisoformat(value)


def reference(query):
    manifest = json.loads((SOURCE / 'manifest.json').read_text())
    encounters = json.loads((SOURCE / 'encounters.json').read_text())
    symptoms = json.loads((SOURCE / 'symptoms.json').read_text())
    revisions = json.loads((SOURCE / 'laboratory_results.json').read_text())
    events = json.loads((ROOT / 'backend/data/surveillance_coverage/v1/laboratory_feed.json').read_text())
    cutoff = dt(query.get('as_of', manifest['snapshot_at']))
    start, end = query.get('start_date', manifest['period_start']), query.get('end_date', manifest['period_end'])
    zone = ZoneInfo(manifest['reporting_timezone'])
    observations = defaultdict(list)
    for row in symptoms:
        if row['status']=='present' and row['experiencer']=='self' and row['temporality']=='current' and dt(row['observed_at'])<=cutoff:
            observations[row['encounter_id']].append(row)
    indices = {}
    for encounter in sorted(encounters, key=lambda row:(dt(row['visited_at']), row['encounter_id'])):
        if encounter['patient_id'] in indices or dt(encounter['visited_at'])>cutoff:
            continue
        if not start<=dt(encounter['visited_at']).astimezone(zone).date().isoformat()<=end:
            continue
        if query.get('visit_type') and encounter['visit_type']!=query['visit_type']:
            continue
        obs = [row for row in observations[encounter['encounter_id']] if row['patient_id']==encounter['patient_id']]
        if any(query['selection']=='total_symptomatic' or row['symptom_id']==query['selection'] for row in obs):
            indices[encounter['patient_id']]=encounter
    latest = {}
    for row in revisions:
        if dt(row['available_at'])<=cutoff and (row['result_id'] not in latest or row['revision']>latest[row['result_id']]['revision']):
            latest[row['result_id']]=row
    rows_by_encounter = defaultdict(list)
    for row in latest.values():
        rows_by_encounter[row['encounter_id']].append(row)
    patient_rows = []
    for patient, encounter in indices.items():
        begin = dt(encounter['visited_at']).astimezone(timezone.utc)
        finish = begin+timedelta(hours=168)
        visible = [row for row in rows_by_encounter[encounter['encounter_id']] if row['patient_id']==patient]
        eligible = [row for row in visible if begin<=dt(row['collected_at'] or row['ordered_at'])<finish]
        positive = {row['pathogen_id'] for row in eligible if row['status'] in ('final','corrected') and row['value']=='positive'}
        definitive = {row['pathogen_id'] for row in eligible if row['status'] in ('final','corrected') and row['value'] in ('positive','negative')}
        day = begin.astimezone(zone).date()
        last = (finish-timedelta(microseconds=1)).astimezone(zone).date()
        coverage = []
        while day<=last:
            known = [row for row in events if row['collection_date']==day.isoformat() and dt(row['available_at'])<=cutoff]
            event = max(known,key=lambda row:dt(row['available_at'])) if known else None
            coverage.append(event or dict(collection_date=day.isoformat(),status='unknown',available_at=None))
            day += timedelta(days=1)
        assessable = finish<=cutoff and all(row['status']=='complete' for row in coverage)
        if not assessable or not eligible:
            outcome = 'unknown_unavailable'
        elif len(positive)>=2:
            outcome = 'multiple_pathogens'
        elif all(row['status']=='pending' for row in eligible):
            outcome = 'pending_only'
        elif (definitive!=set(TARGETS) or any(row['collected_at'] is None or row['status'] not in ('final','corrected') or row['value']=='indeterminate' for row in eligible)):
            outcome = 'incomplete_testing'
        elif positive:
            outcome = ONLY[next(iter(positive))]
        else:
            outcome = 'negative_all_three'
        history = [dict(row, visible_at_as_of=dt(row['available_at'])<=cutoff, selected_latest_revision=latest.get(row['result_id'],{}).get('result_record_id')==row['result_record_id'])
                   for row in revisions if row['encounter_id']==encounter['encounter_id'] and row['patient_id']==patient]
        patient_rows.append(dict(patient_id=patient,index_encounter=encounter,window_end=finish.isoformat(),
            qualifying_symptom_record_ids=[row['symptom_record_id'] for row in observations[encounter['encounter_id']] if row['patient_id']==patient and (query['selection']=='total_symptomatic' or row['symptom_id']==query['selection'])],
            eligible_latest_result_record_ids=[row['result_record_id'] for row in eligible],
            source_revision_history=history,coverage_events=coverage,assessable=assessable,
            outcome=outcome,positive_targets=sorted(positive),definitive_targets=sorted(definitive)))
    return patient_rows


def reconcile(query, payload):
    rows = reference(query)
    data = payload['data']
    total = len(rows)
    manifest = json.loads((SOURCE / 'manifest.json').read_text())
    cutoff = dt(query.get('as_of', manifest['snapshot_at']))
    first = dt(query.get('start_date', manifest['period_start'])).date()
    last = dt(query.get('end_date', manifest['period_end'])).date()
    zone = ZoneInfo(manifest['reporting_timezone'])
    statuses = {row['date']: row['status'] for row in manifest['coverage']}
    scope_complete = all(statuses.get((first + timedelta(days=i)).isoformat()) == 'complete'
        and datetime.combine(first + timedelta(days=i+1), time(), zone) <= cutoff
        for i in range((last-first).days+1))
    assert data['total_cohort_patients']['count'] == (total if scope_complete else None)
    for key, observed in [('mature_cohort_patients', sum(row['assessable'] for row in rows)),
                          ('incomplete_follow_up_patients', sum(not row['assessable'] for row in rows)),
                          ('linkage_excluded_patients', 0)]:
        assert data[key]['count'] == (observed if scope_complete else None)
    expected = Counter(row['outcome'] for row in rows)
    assert data['total_cohort_patients']['observed_count']==total
    assert data['mature_cohort_patients']['observed_count']==sum(row['assessable'] for row in rows)
    assert data['incomplete_follow_up_patients']['observed_count']==sum(not row['assessable'] for row in rows)
    assert data['linkage_excluded_patients']['observed_count']==0
    for outcome in data['outcomes']:
        assert outcome['observed_count']==expected[outcome['outcome_id']]
        assert outcome['count'] == (expected[outcome['outcome_id']] if scope_complete and outcome['outcome_id'] != 'untested' else None)
        fraction = outcome['whole_cohort_proportion']
        assert fraction['denominator']==total
        numerator = None if outcome['outcome_id']=='untested' else expected[outcome['outcome_id']]
        assert fraction['numerator']==numerator
        assert fraction['value']==(numerator/total if numerator is not None and total else None)
    for metric in data['pathogen_positive_patients']:
        target = metric['pathogen_id']
        positive = sum(target in row['positive_targets'] for row in rows)
        tested = sum(target in row['definitive_targets'] for row in rows)
        assert metric['observed_count']==positive
        assert metric['count'] == (positive if scope_complete and all(row['assessable'] for row in rows) else None)
        assert metric['observed_finalized_patient_positivity']['value'] == (positive/tested if tested else None)
        assert metric['observed_finalized_patient_positivity']['numerator']==positive
        assert metric['observed_finalized_patient_positivity']['denominator']==tested
    for node in data['sankey']['nodes']:
        incoming = sum(link['value'] for link in data['sankey']['links'] if link['target']==node['id'])
        outgoing = sum(link['value'] for link in data['sankey']['links'] if link['source']==node['id'])
        if node['layer']!='cohort': assert incoming==node['observed_count']
        if node['layer']!='outcome': assert outgoing==node['observed_count']
    return rows


def main():
    queries = [dict(selection='total_symptomatic'),
               dict(selection='total_symptomatic',start_date='2026-06-01',end_date='2026-06-01'),
               dict(selection='total_symptomatic',start_date='2026-06-21',end_date='2026-06-25'),
               *[dict(selection='fever',start_date='2026-06-01',end_date='2026-06-01',visit_type='inpatient',as_of=cutoff)
                 for cutoff in ('2026-06-05T06:32:59+08:00','2026-06-05T06:33:00+08:00')],
               dict(selection='fever',start_date='2026-11-30',end_date='2026-11-30'),
               dict(selection='cough',start_date='2026-07-12',end_date='2026-07-12'),
               dict(selection='fever',start_date='2026-11-20',end_date='2026-11-20'),
               dict(selection='fever',start_date='2026-06-15',end_date='2026-06-15')]
    cases, examples = [], []
    with TestClient(app) as client:
        for number, query in enumerate(queries):
            response = client.get('/api/surveillance/outcomes',params=query,headers={'X-Request-ID':f'cohort-source-review-{number+1}'})
            response.raise_for_status()
            payload = response.json()
            rows = reconcile(query,payload)
            selected = {}
            for row in rows:
                selected.setdefault(row['outcome'],row)
            if number==0:
                examples = list(selected.values())
            cases.append(dict(query=query,status=response.status_code,source_patient_ids=sorted(row['patient_id'] for row in rows),
                              independently_verified=True,api_response=payload,
                              source_examples=list(selected.values()) if number else []))
    directory = ROOT / 'docs/surveillance'
    (directory/'phase-4.1-reconciliation.json').write_text(json.dumps(dict(synthetic=True,
        method='Independent raw JSON scan and classification; no service aggregation or classification helpers.',
        cases=cases,full_cohort_source_examples=examples),indent=2)+'\n')
    print(f'PASS: {len(cases)} independent source/API reconciliations, {len(examples)} outcome-specific source examples, conserved Sankey flows.')


if __name__=='__main__':
    main()
