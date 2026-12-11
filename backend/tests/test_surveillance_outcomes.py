"""Hand-counted synthetic links, temporal boundaries, availability and conservation."""
from collections import defaultdict
from datetime import datetime
import pytest
from dependencies import get_surveillance_outcomes_service
from main import app
from repositories.surveillance_repository import SurveillanceRepository
from schemas.surveillance import SYMPTOMS, SurveillanceDataset
from schemas.surveillance_outcomes import OutcomesQuery, OutcomesResponse
from scripts.generate_surveillance_coverage import generate_coverage
from services.surveillance_outcomes_service import SurveillanceOutcomesService
from services.surveillance_validation import load_dataset


@pytest.fixture(scope='module')
def template():
    return load_dataset().model_dump(mode='json')


def repository(template, specs, lab_specs):
    """Real source validation and feed generator, entirely in memory."""
    encounters, symptoms, labs = [], [], []
    for i, spec in enumerate(specs, 1):
        instant = spec.get('visited_at', '2026-06-01T09:00:00+08:00')
        e = dict(template['encounters'][0], encounter_id=f'SYN-SW-E{i:04d}', patient_id=f"SYN-SW-P{spec.get('patient', i):04d}",
                 visited_at=instant, visit_type=spec.get('visit_type', 'outpatient'), assessment_status='partial' if spec.get('symptom_status') == 'unknown' else 'complete', measured_temp_c=38.2,
                 temperature_measured_at=instant, acute_respiratory_illness='present', respiratory_onset_date='2026-06-01')
        encounters.append(e)
        for key in SYMPTOMS:
            symptoms.append(dict(template['symptoms'][0], symptom_record_id=f'SYN-SW-S{len(symptoms)+1:05d}',
                patient_id=e['patient_id'], encounter_id=e['encounter_id'], symptom_id=key,
                status=spec.get('symptom_status', 'present' if key in spec.get('symptoms', ['fever','cough']) else 'absent'),
                observed_at=spec.get('observed_at', instant), experiencer=spec.get('experiencer','self'),
                temporality=spec.get('temporality','current'), onset_date=None, onset_precision='unknown'))
    for n, spec in enumerate(lab_specs, 1):
        e = encounters[spec.get('encounter', 1)-1]
        number, revision = spec.get('number', n), spec.get('revision', 1)
        status, value = spec.get('status','final'), spec.get('value','negative')
        collected = spec.get('collected_at','2026-06-01T10:00:00+08:00')
        available = spec.get('available_at','2026-06-02T06:00:00+08:00')
        labs.append(dict(template['laboratory_results'][0], result_id=f'SYN-SW-R{number:05d}', result_record_id=f'SYN-SW-R{number:05d}-V{revision}',
            revision=revision, supersedes_revision=revision-1 if revision>1 else None,
            patient_id=e['patient_id'], encounter_id=e['encounter_id'], order_id=f'SYN-SW-O{number:04d}',
            specimen_id=f'SYN-SW-SP{number:04d}' if collected else None, pathogen_id=spec.get('pathogen','COVID19'), method='pcr',
            status=status, value=value, ordered_at=e['visited_at'], collected_at=collected,
            resulted_at=available if status in ('final','corrected') else None, available_at=available))
    manifest = dict(template['manifest'], period_end='2026-06-30', patient_count=len({e['patient_id'] for e in encounters}), encounter_count=len(encounters))
    manifest['coverage'] = [dict(date=f'2026-06-{day:02d}',status='complete',note='Synthetic fixture feed.') for day in range(1,31)]
    manifest['files'] = {name:dict(template['manifest']['files'][name],rows=len(rows)) for name,rows in
                         [('encounters.json',encounters),('symptoms.json',symptoms),('laboratory_results.json',labs)]}
    data = SurveillanceDataset.model_validate(dict(manifest=manifest,encounters=encounters,symptoms=symptoms,laboratory_results=labs))
    return SurveillanceRepository(data, generate_coverage(data))


def query(**updates):
    return OutcomesQuery.model_validate(dict(selection='fever',start_date='2026-06-01',end_date='2026-06-01') | updates)


def groups(r):
    return {row.outcome_id:row for row in r.data.outcomes}


def conservation(r):
    d=r.data; n=d.total_cohort_patients.observed_count
    assert n==sum(getattr(d,k).observed_count for k in ('mature_cohort_patients','incomplete_follow_up_patients','linkage_excluded_patients'))
    assert n==sum(row.observed_count for row in d.outcomes)
    for row in d.outcomes:
        assert row.whole_cohort_proportion.denominator==n
    for node in d.sankey.nodes:
        incoming=sum(x.value for x in d.sankey.links if x.target==node.id)
        outgoing=sum(x.value for x in d.sankey.links if x.source==node.id)
        if node.layer!='cohort': assert incoming==node.observed_count
        if node.layer!='outcome': assert outgoing==node.observed_count
    for row in d.pathogen_positive_patients:
        f=row.observed_finalized_patient_positivity
        assert f.numerator<=f.denominator
        assert f.value==(f.numerator/f.denominator if f.denominator else None)


@pytest.fixture(scope='module')
def study(template):
    specs=[dict(patient=1),dict(patient=1,visited_at='2026-06-02T09:00:00+08:00')]+[dict(patient=p) for p in range(2,13)]
    labs=[]
    def panel(e, values):
        for pathogen,value in zip(('COVID19','FLU_A','FLU_B'),values):
            labs.append(dict(encounter=e,pathogen=pathogen,value=value,number=len(labs)+1))
    panel(1,['positive','negative','negative'])
    labs.append(dict(encounter=2,pathogen='FLU_A',value='positive',number=len(labs)+1,collected_at='2026-06-02T10:00:00+08:00',available_at='2026-06-03T06:00:00+08:00'))
    panel(3,['negative','negative','negative']);panel(4,['negative','positive','negative']);panel(5,['negative','negative','positive'])
    panel(6,['positive','positive']);panel(7,['positive'])
    labs.append(dict(encounter=8,status='pending',value=None,collected_at=None,number=len(labs)+1))
    # E9/P8 deliberately has no testing. E10 has indeterminate testing.
    panel(10,['indeterminate','negative','negative'])
    labs.append(dict(encounter=11,status='cancelled',value=None,collected_at=None,number=len(labs)+1))
    panel(12,['negative','negative','negative']); number=labs[-3]['number']
    labs.append(dict(encounter=12,number=number,revision=2,status='corrected',value='positive',available_at='2026-06-03T06:00:00+08:00'))
    panel(13,['negative','negative','negative'])
    labs.append(dict(encounter=13,value='positive',number=len(labs)+1,collected_at='2026-06-02T10:00:00+08:00',available_at='2026-06-03T06:00:00+08:00'))
    return SurveillanceOutcomesService(repository(template,specs,labs))


def test_hand_counted_outcomes_and_distinct_denominators(study):
    r=study.outcomes(query(),'hand-count'); g=groups(r)
    assert {k:v.observed_count for k,v in g.items()}==dict(covid19_only=3,influenza_a_only=1,influenza_b_only=1,multiple_pathogens=1,negative_all_three=1,incomplete_testing=3,pending_only=1,untested=0,unknown_unavailable=1,linkage_excluded=0)
    assert r.data.total_cohort_patients.count==r.data.mature_cohort_patients.count==12
    covid=r.data.pathogen_positive_patients[0]
    assert covid.observed_count==5>g['covid19_only'].observed_count
    assert covid.observed_finalized_patient_positivity.denominator==8
    assert covid.whole_cohort_observed_positive_proportion.denominator==12
    assert covid.observed_finalized_patient_positivity.value==5/8
    assert g['untested'].count is None and g['untested'].whole_cohort_proportion.value is None
    conservation(r)


def test_earliest_index_and_no_other_encounter_borrowing(study):
    _,rows,_=study.inspect(query()); p=next(r for r in rows if r.encounter.patient_id=='SYN-SW-P0001')
    assert p.encounter.encounter_id=='SYN-SW-E0001' and p.positives=={'COVID19'}
    assert p.ignored_other_encounter==1 and len(rows)==12


@pytest.mark.parametrize('spec,count',[(dict(experiencer='family'),0),(dict(temporality='past'),0),(dict(temporality='resolved'),0),(dict(symptoms=[]),0),(dict(symptom_status='uncertain'),0),(dict(symptom_status='unknown'),0),(dict(symptom_status='absent'),0),({},1)])
def test_current_present_self(template,spec,count):
    r=SurveillanceOutcomesService(repository(template,[spec],[])).outcomes(query(),'selection')
    assert r.data.total_cohort_patients.observed_count==count


@pytest.mark.parametrize('selection',['ili','total_symptomatic','cough'])
def test_syndromes(study,selection):
    assert study.outcomes(query(selection=selection),'syndrome').data.total_cohort_patients.observed_count==12


def test_visit_type_and_earliest_qualifying_not_first_nonqualifying(template):
    repo=repository(template,[dict(patient=1,symptoms=[]),dict(patient=1,visit_type='inpatient'),dict(patient=2)],[])
    service=SurveillanceOutcomesService(repo)
    _,rows,_=service.inspect(query(visit_type='inpatient'))
    assert len(rows)==1 and rows[0].encounter.encounter_id=='SYN-SW-E0002'


def test_timestamp_tie_id_order(template):
    repo=repository(template,[dict(patient=1),dict(patient=1)],[])
    repo.dataset=repo.dataset.model_copy(update={'encounters':list(reversed(repo.dataset.encounters))})
    assert SurveillanceOutcomesService(repo).inspect(query())[1][0].encounter.encounter_id=='SYN-SW-E0001'


@pytest.mark.parametrize('collected,eligible', [('2026-06-01T09:00:00+08:00',True),('2026-06-08T08:59:59.999999+08:00',True),('2026-06-08T09:00:00+08:00',False),('2026-06-08T09:00:00.000001+08:00',False),('2026-06-08T00:59:59Z',True),('2026-06-08T01:00:00Z',False)])
def test_collection_boundary_and_late_report(template,collected,eligible):
    available='2026-06-09T06:00:00+08:00' if collected.startswith('2026-06-08') else '2026-06-02T06:00:00+08:00'
    repo=repository(template,[{}],[dict(value='positive',collected_at=collected,available_at=available)])
    row=SurveillanceOutcomesService(repo).inspect(query())[1][0]
    assert bool(row.positives)==eligible and row.ignored_outside_window==int(not eligible)
    assert len(row.coverage)==8 and row.window_end==datetime.fromisoformat('2026-06-08T09:00:00+08:00')


def test_historical_revisions_and_delay(study):
    before=study.outcomes(query(as_of='2026-06-03T05:59:59+08:00'),'before')
    after=study.outcomes(query(as_of='2026-06-03T06:00:00+08:00'),'after')
    assert before.data.pathogen_positive_patients[0].observed_count==3
    assert after.data.pathogen_positive_patients[0].observed_count==5
    assert before.data.pathogen_positive_patients[0].count is None
    assert after.data.incomplete_follow_up_patients.observed_count==12
    assert groups(after)['unknown_unavailable'].observed_count==12
    conservation(before);conservation(after)


def test_positive_retraction(template):
    repo=repository(template,[{}],[dict(number=1,value='positive'),dict(number=1,revision=2,status='corrected',value='negative',available_at='2026-06-03T06:00:00+08:00')])
    service=SurveillanceOutcomesService(repo)
    assert service.outcomes(query(as_of='2026-06-02T06:00:00+08:00'),'before').data.pathogen_positive_patients[0].observed_count==1
    assert service.outcomes(query(),'after').data.pathogen_positive_patients[0].observed_count==0


def test_absence_never_means_untested(template):
    r=SurveillanceOutcomesService(repository(template,[{}],[])).outcomes(query(),'absent')
    assert r.data.mature_cohort_patients.observed_count==1 and groups(r)['unknown_unavailable'].observed_count==1
    assert groups(r)['untested'].count is None


@pytest.mark.parametrize('day',['2026-06-03','2026-06-08'])
def test_each_collection_day_coverage(template,day):
    repo=repository(template,[{}],[dict(value='positive')]);repo.laboratory_coverage_by_day.pop(datetime.fromisoformat(day).date())
    r=SurveillanceOutcomesService(repo).outcomes(query(),'coverage')
    assert r.data.incomplete_follow_up_patients.observed_count==1
    assert r.data.pathogen_positive_patients[0].observed_count==1 and r.data.pathogen_positive_patients[0].count is None
    conservation(r)


def test_outside_manifest_follow_up(template):
    repo=repository(template,[dict(visited_at='2026-06-30T09:00:00+08:00')],[])
    r=SurveillanceOutcomesService(repo).outcomes(query(start_date='2026-06-30',end_date='2026-06-30'),'tail')
    assert r.data.quality.time_closed_patients==1 and r.data.mature_cohort_patients.observed_count==0
    assert groups(r)['unknown_unavailable'].observed_count==1


@pytest.mark.parametrize('eid,pid',[('SYN-SW-E9999','SYN-SW-P0001'),('SYN-SW-E0001','SYN-SW-P9999'),(None,'SYN-SW-P0001')])
def test_defensive_linkage_quarantine(template,eid,pid):
    repo=repository(template,[{}],[dict(value='positive')])
    # Simulate a broken upstream adapter AFTER the strict repository's validation.
    row=repo.dataset.laboratory_results[0].model_copy(update={'encounter_id':eid,'patient_id':pid})
    repo.results_as_of=lambda cutoff:[row]
    r=SurveillanceOutcomesService(repo).outcomes(query(),'broken-link')
    assert r.data.total_cohort_patients.observed_count==r.data.linkage_excluded_patients.observed_count==1
    assert groups(r)['linkage_excluded'].observed_count==1 and r.data.pathogen_positive_patients[0].count is None
    conservation(r)


def test_no_coverage_metadata(template):
    repo=repository(template,[{}],[dict(value='positive')]);repo.laboratory_coverage=None;repo.laboratory_coverage_by_day=defaultdict(list)
    assert groups(SurveillanceOutcomesService(repo).outcomes(query(),'no-metadata'))['unknown_unavailable'].observed_count==1


def test_empty_cohort_and_zero_denominators(template):
    r=SurveillanceOutcomesService(repository(template,[dict(symptoms=[])],[])).outcomes(query(),'empty')
    assert r.data.total_cohort_patients.count==0
    assert all(x.whole_cohort_proportion.value is None for x in r.data.outcomes)
    assert all(x.observed_finalized_patient_positivity.value is None for x in r.data.pathogen_positive_patients)
    conservation(r)


def test_api_contract_and_request_id(client,study):
    app.dependency_overrides[get_surveillance_outcomes_service]=lambda:study
    try:
        r=client.get('/api/surveillance/outcomes',params=dict(selection='fever',start_date='2026-06-01',end_date='2026-06-01',follow_up_days=7),headers={'X-Request-ID':'cohort-test'})
        assert r.status_code==200
        parsed=OutcomesResponse.model_validate(r.json());conservation(parsed)
        assert parsed.meta.request_id==r.headers['X-Request-ID']=='cohort-test'
        assert parsed.data.total_cohort_patients.count==12
        paths=client.get('/openapi.json').json()['paths']
        parameters=paths['/api/surveillance/outcomes']['get']['parameters']
        assert {row['name'] for row in parameters}=={'selection','start_date','end_date','visit_type','as_of','follow_up_days'}
        assert next(row for row in parameters if row['name']=='selection')['required'] is True
        assert set(paths['/api/surveillance/outcomes'])=={'get'}
    finally:
        app.dependency_overrides.pop(get_surveillance_outcomes_service,None)


@pytest.mark.parametrize('params',[{},dict(selection='unknown'),dict(selection='fever',follow_up_days=8),dict(selection='fever',as_of='2026-06-01T09:00:00'),dict(selection='fever',as_of='2027-01-01T00:00:00Z'),dict(selection='fever',start_date='2026-06-02',end_date='2026-06-01'),dict(selection='fever',start_date='2026-05-01'),dict(selection='fever',unexpected='value')])
def test_query_errors(client,params):
    r=client.get('/api/surveillance/outcomes',params=params)
    assert r.status_code==422 and r.json()['error']['code']=='INVALID_REQUEST'
    assert r.json()['error']['request_id']==r.headers['X-Request-ID']


def test_index_range_does_not_use_first_ever_encounter(study):
    _,rows,_=study.inspect(query(start_date='2026-06-02',end_date='2026-06-02'))
    assert len(rows)==1 and rows[0].encounter.encounter_id=='SYN-SW-E0002'
    assert rows[0].positives=={'FLU_A'}


@pytest.mark.parametrize('status',['partial','missing','unknown'])
def test_explicit_incomplete_feed_statuses(template,status):
    repo=repository(template,[{}],[dict(value='positive')])
    day=datetime.fromisoformat('2026-06-03').date()
    repo.laboratory_coverage_by_day[day]=[repo.laboratory_coverage_by_day[day][-1].model_copy(update={'status':status})]
    r=SurveillanceOutcomesService(repo).outcomes(query(),'feed-status')
    assert r.data.incomplete_follow_up_patients.observed_count==1
    assert groups(r)['unknown_unavailable'].observed_count==1
    assert r.data.pathogen_positive_patients[0].observed_count==1


def test_index_feed_partial_gates_complete_counts_without_dropping_patients(study):
    repo=study.repository
    day=datetime.fromisoformat('2026-06-01').date()
    original=repo.symptom_coverage[day]
    repo.symptom_coverage[day]=original.model_copy(update={'status':'partial'})
    try:
        r=study.outcomes(query(),'partial-index')
        assert r.data.total_cohort_patients.count is None
        assert r.data.total_cohort_patients.observed_count==12
        assert all(x.count is None for x in r.data.outcomes)
        conservation(r)
    finally:
        repo.symptom_coverage[day]=original


def test_historical_observations_and_temperature_are_not_leaked(template):
    repo=repository(template,[dict(observed_at='2026-06-02T09:00:00+08:00')],[])
    service=SurveillanceOutcomesService(repo)
    assert service.outcomes(query(as_of='2026-06-01T12:00:00+08:00'),'not-observed').data.total_cohort_patients.observed_count==0
    assert service.outcomes(query(),'observed').data.total_cohort_patients.observed_count==1
    repo=repository(template,[{}],[])
    e=repo.dataset.encounters[0].model_copy(update={'temperature_measured_at':datetime.fromisoformat('2026-06-02T09:00:00+08:00')})
    repo.dataset=repo.dataset.model_copy(update={'encounters':[e]})
    assert SurveillanceOutcomesService(repo).outcomes(query(selection='ili',as_of='2026-06-01T12:00:00+08:00'),'not-measured').data.total_cohort_patients.observed_count==0


@pytest.mark.parametrize('cutoff,closed',[('2026-06-08T08:59:59.999999+08:00',False),('2026-06-08T09:00:00+08:00',True)])
def test_time_closed_boundary_is_separate_from_feed_reconciliation(template,cutoff,closed):
    service=SurveillanceOutcomesService(repository(template,[{}],[]))
    r=service.outcomes(query(as_of=cutoff),'window-closure')
    assert r.data.quality.time_closed_patients==int(closed)
    # Closing the clock window alone cannot grant coverage for its final collection day.
    assert r.data.incomplete_follow_up_patients.observed_count==1


def test_classifier_precedence_with_unresolved_repeated_testing(template):
    from services.surveillance_outcomes_service import classify_testing
    repo=repository(template,[{}],[dict(pathogen='COVID19'),dict(pathogen='FLU_A'),dict(pathogen='FLU_B')])
    negative=repo.dataset.laboratory_results
    pending=negative[0].model_copy(update={'status':'pending','value':None,'collected_at':None})
    positive=[negative[0].model_copy(update={'value':'positive'}),*negative[1:]]
    assert classify_testing([*negative,pending])[0]=='incomplete_testing'
    assert classify_testing([*positive,pending])[0]=='incomplete_testing'
    positive[1]=positive[1].model_copy(update={'value':'positive'})
    assert classify_testing([*positive,pending])[0]=='multiple_pathogens'
