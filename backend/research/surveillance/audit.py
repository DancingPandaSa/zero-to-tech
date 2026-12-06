"""Independent raw-row reconciliation and source data-quality profiling for offline research."""
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from schemas.surveillance import PATHOGENS
from services.surveillance_validation import DEFAULT_DIRECTORY, validate_dataset
from services.surveillance_coverage import DEFAULT_COVERAGE_DIRECTORY
from .analysis import SYMPTOMS, describe, research_days


def stamp(value):
    return datetime.fromisoformat(value)


def raw_sources():
    return {name: json.loads((DEFAULT_DIRECTORY / filename).read_text()) for name, filename in
            [('encounters','encounters.json'),('symptoms','symptoms.json'),('labs','laboratory_results.json'),('manifest','manifest.json')]} | {
        'coverage_events': json.loads((DEFAULT_COVERAGE_DIRECTORY / 'laboratory_feed.json').read_text())}


def reference_ili(encounter, rows, cutoff, zone):
    """Independent literal eligibility audit, not a replacement production rule."""
    cough = next((row for row in rows if row['symptom_id']=='cough'), None)
    present = cough is not None and (cough['status'],cough['experiencer'],cough['temporality'])==('present','self','current')
    absent = cough is not None and cough['experiencer']=='self' and (cough['status']=='absent' or cough['temporality'] in ('past','resolved'))
    age = (stamp(encounter['visited_at']).astimezone(zone).date()-stamp(encounter['respiratory_onset_date']).date()).days if encounter['respiratory_onset_date'] else None
    temperature = encounter['measured_temp_c'] if encounter['temperature_measured_at'] and stamp(encounter['temperature_measured_at'])<=cutoff else None
    if encounter['acute_respiratory_illness']=='absent' or absent or temperature is not None and temperature<38 or age is not None and not 0<=age<=10:
        return 'not_met'
    if encounter['acute_respiratory_illness']=='unknown' or temperature is None or age is None or not present:
        return 'insufficient_information'
    return 'met'


def reference_day(raw, day, cutoff):
    """Scan explicit raw keys independently of production aggregation and revision selection."""
    zone=ZoneInfo(raw['manifest']['reporting_timezone'])
    visible={row['encounter_id']:row for row in raw['encounters'] if stamp(row['visited_at'])<=cutoff}
    visits={key:row for key,row in visible.items() if stamp(row['visited_at']).astimezone(zone).date()==day}
    symptoms=defaultdict(list)
    for row in raw['symptoms']:
        if row['encounter_id'] in visits and row['patient_id']==visits[row['encounter_id']]['patient_id'] and stamp(row['observed_at'])<=cutoff:
            symptoms[row['encounter_id']].append(row)
    patients={key:set() for key in SYMPTOMS}; evaluated={key:set() for key in SYMPTOMS}
    for key, encounter in visits.items():
        for row in symptoms[key]:
            if row['symptom_id'] in patients and row['experiencer']=='self' and row['temporality']=='current':
                if row['status']=='present':patients[row['symptom_id']].add(row['patient_id'])
                if row['status'] in ('present','absent'):evaluated[row['symptom_id']].add(row['patient_id'])
        state=reference_ili(encounter,symptoms[key],cutoff,zone)
        if state=='met':patients['ili'].add(encounter['patient_id'])
        if state!='insufficient_information':evaluated['ili'].add(encounter['patient_id'])
    latest={}
    for row in raw['labs']:
        if row['encounter_id'] in visible and stamp(row['available_at'])<=cutoff:
            if row['result_id'] not in latest or row['revision']>latest[row['result_id']]['revision']:latest[row['result_id']]=row
    collected=[row for row in latest.values() if row['collected_at'] and stamp(row['collected_at']).astimezone(zone).date()==day]
    targets={}
    for target in PATHOGENS:
        rows=[row for row in collected if row['pathogen_id']==target]
        definitive=[row for row in rows if row['status'] in ('final','corrected') and row['value'] in ('positive','negative')]
        positive=[row for row in definitive if row['value']=='positive']
        targets[target]={'positive_patient_ids':sorted({row['patient_id'] for row in positive}),
            'collected_items':len(rows),'definitive_items':len(definitive),'positive_items':len(positive),
            'selected_result_record_ids':[row['result_record_id'] for row in rows]}
    source_status=next(row['status'] for row in raw['manifest']['coverage'] if row['date']==day.isoformat())
    beginning=datetime.combine(day,time(),zone)
    symptom_status='future' if beginning>cutoff else source_status if source_status=='missing' or beginning+timedelta(days=1)<=cutoff else 'partial'
    known=[row for row in raw['coverage_events'] if row['collection_date']==day.isoformat() and stamp(row['available_at'])<=cutoff]
    lab_status=max(known,key=lambda row:stamp(row['available_at']))['status'] if known else 'unknown'
    return {'date':day.isoformat(),'as_of':cutoff.isoformat(),'encounter_ids':sorted(visits),
        'visit_patient_ids':sorted({row['patient_id'] for row in visits.values()}),
        'symptom_patient_ids':{key:sorted(values) for key,values in patients.items()},
        'evaluated_patient_ids':{key:sorted(values) for key,values in evaluated.items()},
        'laboratory':targets,'symptom_coverage':symptom_status,'laboratory_coverage':lab_status}


def assert_reconciled(row, evidence):
    if (row['symptom_coverage'],row['laboratory_coverage'])!=(evidence['symptom_coverage'],evidence['laboratory_coverage']):
        raise ValueError(f"Coverage reconciliation failed: {row['date']}")
    if row['visit_patients']['observed_count']!=len(evidence['visit_patient_ids']):raise ValueError('Visit patient reconciliation failed.')
    for key in SYMPTOMS:
        actual=row['symptoms'][key]
        numerator=len(evidence['symptom_patient_ids'][key]);denominator=len(evidence['evaluated_patient_ids'][key])
        assert actual['patients']['observed_count']==numerator,(row['date'],key,'patients')
        assert actual['rate']['observed_numerator']==numerator and actual['rate']['observed_denominator']==denominator,(row['date'],key,'rate')
        expected=numerator/denominator if denominator and evidence['symptom_coverage']=='complete' else None
        assert actual['rate']['value']==expected,(row['date'],key,'available rate')
        assert actual['patients']['value']==(numerator if evidence['symptom_coverage']=='complete' else None)
    for key in PATHOGENS:
        actual=row['laboratory'][key];expected=evidence['laboratory'][key]
        for name in ('collected_items','definitive_items','positive_items'):
            assert actual[name]['observed_count']==expected[name],(row['date'],key,name)
            assert actual[name]['value']==(expected[name] if evidence['laboratory_coverage']=='complete' else None)
        assert actual['positive_patients']['observed_count']==len(expected['positive_patient_ids'])
        assert actual['positive_patients']['value']==(len(expected['positive_patient_ids']) if evidence['laboratory_coverage']=='complete' else None)
        expected_rate=expected['positive_items']/expected['definitive_items'] if expected['definitive_items'] and evidence['laboratory_coverage']=='complete' else None
        assert actual['test_positivity']['value']==expected_rate


def reconciliation(repository, rows):
    raw=raw_sources();cutoff=repository.dataset.manifest.snapshot_at;examples=[]
    selected={'2026-06-01','2026-06-15','2026-07-12','2026-08-15','2026-11-20','2026-11-30'}
    for row in rows:
        expected=reference_day(raw,stamp(row['date']).date(),cutoff)
        assert_reconciled(row,expected)
        if row['date'] in selected:examples.append({'analysis':row,'source_evidence':expected})
    history=[row for row in raw['labs'] if row['result_id']=='SYN-SW-R00001']
    correction=next(row for row in history if row['revision']==2)
    day=stamp(correction['collected_at']).astimezone(ZoneInfo(raw['manifest']['reporting_timezone'])).date()
    historical=[]
    for cutoff in (stamp(correction['available_at'])-timedelta(microseconds=1),stamp(correction['available_at'])):
        actual=research_days(repository,day,day,cutoff)[0];expected=reference_day(raw,day,cutoff);assert_reconciled(actual,expected)
        historical.append({'analysis':actual,'source_evidence':expected,'logical_result_history':history})
    return {'synthetic':True,'all_calendar_days_checked':len(rows),'patient_and_rate_series_checked':len(SYMPTOMS),
        'pathogens_checked':len(PATHOGENS),'method':'Independent raw JSON joins, literal symptom/ILI checks, latest-visible revisions and coverage lookup.',
        'passed':True,'examples':examples,'historical_correction_examples':historical}


def source_audit(repository, rows, historical):
    dataset=repository.dataset;zone=ZoneInfo(dataset.manifest.reporting_timezone)
    latest=repository.results_as_of(dataset.manifest.snapshot_at)
    histories=defaultdict(list)
    for row in dataset.laboratory_results:histories[row.result_id].append(row)
    first_delays=[];last_delays=[];report_lags=[];collection_lags=[];flips=Counter();outside=[]
    notifications=defaultdict(lambda:{'first_finalized_result_items':0,'first_positive_result_items':0,'corrected_result_items':0,'positive_retractions':0})
    for history in histories.values():
        history.sort(key=lambda row:row.revision)
        finalized=[row for row in history if row.status in ('final','corrected')]
        if finalized:
            first,last=finalized[0],finalized[-1]
            first_delays.append((first.available_at-first.collected_at).total_seconds()/3600)
            last_delays.append((last.available_at-last.collected_at).total_seconds()/3600)
            report_lags.append((first.available_at-first.resulted_at).total_seconds()/3600)
            encounter=repository.encounters_by_id[first.encounter_id]
            collection_lags.append((first.collected_at-encounter.visited_at).total_seconds()/3600)
            notice=notifications[first.available_at.astimezone(zone).date().isoformat()]
            notice['first_finalized_result_items']+=1;notice['first_positive_result_items']+=int(first.value=='positive')
        for previous,current in zip(history,history[1:]):
            if current.status=='corrected':
                flips[f'{previous.value}_to_{current.value}']+=1
                notice=notifications[current.available_at.astimezone(zone).date().isoformat()]
                notice['corrected_result_items']+=1;notice['positive_retractions']+=int(previous.value=='positive' and current.value!='positive')
    for row in latest:
        if row.collected_at and not dataset.manifest.period_start<=row.collected_at.astimezone(zone).date()<=dataset.manifest.period_end:
            outside.append(row.result_record_id)
    monthly=[]
    months=sorted({row['date'][:7] for row in rows})
    for month in months:
        encounters=[row for row in dataset.encounters if row.visited_at.astimezone(zone).strftime('%Y-%m')==month]
        labs=[row for row in latest if row.collected_at and row.collected_at.astimezone(zone).strftime('%Y-%m')==month]
        monthly.append({'month':month,'observed_unique_visit_patients':len({row.patient_id for row in encounters}),
            'observed_encounters':len(encounters),'visit_type_counts':dict(sorted(Counter(row.visit_type for row in encounters).items())),
            'observed_collected_test_items':len(labs),'observed_unique_specimens':len({row.specimen_id for row in labs}),
            'observed_test_methods':dict(sorted(Counter(row.method for row in labs).items())),
            'symptom_complete_days':sum(row['symptom_coverage']=='complete' for row in rows if row['date'].startswith(month)),
            'lab_complete_days':sum(row['laboratory_coverage']=='complete' for row in rows if row['date'].startswith(month))})
    availability={}
    for lag in ('1','3','7'):
        samples=[row['snapshots_by_days_after_day_start'][lag] for row in historical]
        availability[lag]={'right_censored_days':sum(row['right_censored'] for row in samples),
            'laboratory_status_days':dict(sorted(Counter(row['data']['laboratory_coverage'] for row in samples if row['data']).items()))}
    primary = {row.patient_id: row for row in dataset.encounters[:dataset.manifest.patient_count]}
    return {'synthetic':True,'source_validation':validate_dataset(dataset),
        'repeat_encounters_before_primary_timestamp': [row.encounter_id for row in dataset.encounters[dataset.manifest.patient_count:]
            if row.visited_at < primary[row.patient_id].visited_at],
        'period_observed_positive_patients': {target: len({row.patient_id for row in latest if row.pathogen_id == target
            and row.status in ('final','corrected') and row.value == 'positive' and row.collected_at
            and dataset.manifest.period_start <= row.collected_at.astimezone(zone).date() <= dataset.manifest.period_end}) for target in PATHOGENS},
        'date_semantics':{'reporting_timezone':dataset.manifest.reporting_timezone,'visit_start':dataset.manifest.period_start.isoformat(),
            'visit_end':dataset.manifest.period_end.isoformat(),'snapshot_at':dataset.manifest.snapshot_at.isoformat(),
            'specimen_collection_start':min(row.collected_at for row in latest if row.collected_at).isoformat(),
            'specimen_collection_end':max(row.collected_at for row in latest if row.collected_at).isoformat(),
            'last_available_record':max(row.available_at for row in dataset.laboratory_results).isoformat()},
        'symptom_coverage_days':dict(sorted(Counter(row['symptom_coverage'] for row in rows).items())),
        'laboratory_coverage_days':dict(sorted(Counter(row['laboratory_coverage'] for row in rows).items())),
        'latest_result_statuses':dict(sorted(Counter(row.status for row in latest).items())),
        'latest_result_values':dict(sorted(Counter(row.value or 'not_finalized' for row in latest).items())),
        'latest_uncollected_result_items':sum(row.collected_at is None for row in latest),
        'latest_uncollected_orders':len({row.order_id for row in latest if row.collected_at is None}),
        'outside_collection_period_result_record_ids':outside,'correction_directions':dict(sorted(flips.items())),
        'reporting_delays_hours':{'first_finalized_availability':describe(first_delays),'latest_finalized_availability':describe(last_delays),
            'result_to_first_availability':describe(report_lags),'visit_to_collection':describe(collection_lags)},
        'first_finalized_delay_values_hours':first_delays,'latest_finalized_delay_values_hours':last_delays,
        'availability_date_notifications':dict(sorted(notifications.items())),
        'notification_coverage':'Not established for an availability-date feed. These are observed result-item messages, not complete report-date patient totals or new infections.',
        'monthly_observed_context':monthly,'historical_snapshot_coverage':availability,
        'suitability':'Suitable for descriptive pipeline and missing-data exercises; unsuitable for validating an early-warning signal or real-world epidemiological effect.'}
