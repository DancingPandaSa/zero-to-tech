"""Controlled teaching examples; never tuned to held-out benchmark scores."""
from datetime import date, timedelta
import json
import xml.etree.ElementTree as ET
import pytest
from research.anomalies.algorithms import run, ewma_step, cusum_step
from research.anomalies.benchmark import generate
from research.anomalies.freeze import load, DIRECTORY
from research.anomalies.evaluation import score
from research.anomalies.__main__ import build, OUTPUT


def days(values):
    return [{'date':(date(2030,1,1)+timedelta(days=i)).isoformat(),'value':v,
             'coverage':'complete' if v is not None else 'missing'} for i,v in enumerate(values)]


def config(method, **extra):
    return {'id':'teaching','method':method,'window':3,'threshold':2,**extra}


def test_known_z_and_exact_threshold():
    r=run(days([1,2,3,4]),config('z'))[-1]
    assert r['baseline_mean']==2 and r['baseline_sample_sd']==1
    assert r['signal']==2 and r['detected'] is False
    assert run(days([1,2,3,4.01]),config('z'))[-1]['detected'] is True


def test_known_ewma_initialization_and_limit():
    assert ewma_step(2,4,.5)==3
    assert ewma_step(3,4,.5)==3.5
    trace=run(days([1,2,3,4,4]),config('ewma', **{'lambda':.5,'threshold':3}))
    assert trace[3]['signal']==3 and trace[4]['signal']==3.5
    assert trace[3]['threshold']==3.5
    assert trace[3]['state_age']==1 and trace[4]['state_age']==2
    exact=run(days([1,2,3,5]),config('ewma', **{'lambda':.5,'threshold':3}))[-1]
    assert exact['signal']==exact['threshold']==3.5 and exact['detected'] is False


def test_cusum_known_sequence_boundary_and_reset():
    state=0;seq=[]
    for z in (1,1,-1):
        state=cusum_step(state,z,.5);seq.append(state)
    assert seq==[.5,1,0]
    trace=run(days([-1,0,1,1.5,1.5,-1]),config('cusum',reference=.5,threshold=1))
    assert trace[3]['signal']==1 and trace[3]['detected'] is False
    assert trace[4]['signal']==2 and trace[4]['detected'] is True
    assert trace[4]['reset'] and trace[4]['state_after']==0
    assert trace[5]['signal']==0


@pytest.mark.parametrize('coverage',['missing','partial','unknown'])
def test_missing_and_partial_reset_without_hidden_zero(coverage):
    rows=days([1,2,3,4,999,4]);rows[4]['coverage']=coverage
    for method,extra in [('ewma',{'lambda':.5}),('cusum',{'reference':.5})]:
        trace=run(rows,config(method,**extra))
        assert trace[4]['value'] is None and trace[4]['detected'] is None and trace[4]['reset']
        if method=='ewma':
            assert trace[5]['signal']==3 and trace[5]['state_age']==1
    assert run(rows,config('z'))[5]['reason']=='incomplete_history'


@pytest.mark.parametrize('method,extra',[('z',{}),('ewma',{'lambda':.2}),('cusum',{'reference':.5})])
def test_zero_variance_and_insufficient_history(method,extra):
    trace=run(days([0,0,0,0,3]),config(method,**extra))
    assert all(p['detected'] is None for p in trace)
    assert trace[0]['reason']=='insufficient_history' and trace[3]['reason']=='zero_variance'
    assert trace[3]['value']==0
    incomplete=run(days([1,None,3,4,5]),config(method,**extra))
    assert incomplete[3]['reason']=='incomplete_history'


@pytest.mark.parametrize('method,extra',[('z',{}),('ewma',{'lambda':.2}),('cusum',{'reference':.5})])
def test_future_values_and_labels_cannot_change_earlier_outputs(method,extra):
    initial=days([1,2,3,4,2,3,9,1])
    changed=days([1,2,3,4,2,3,9999,-9999])
    for d in changed:d['ground_truth_anomaly']=True
    c=config(method,**extra)
    assert run(initial,c)[:6]==run(changed,c)[:6]==run(initial[:6],c)


def test_point_event_metrics_and_delay():
    trace=[{'date':d['date'],'detected':v} for d,v in zip(days([1]*5),[False,True,None,False,True])]
    events=[{'event_id':'a','start_date':'2030-01-02','end_date':'2030-01-04'}]
    r=score(trace,events)
    assert (r['tp'],r['fp'],r['tn'],r['fn'],r['unavailable_days'])==(1,1,1,1,1)
    assert r['precision']=={'numerator':1,'denominator':2,'value':.5}
    assert r['recall']['value']==r['false_positive_rate']['value']==.5
    assert r['events'][0]['delay_calendar_days']==0
    delayed=score([{'date':d['date'],'detected':v} for d,v in zip(days([1]*5),[False,False,None,True,False])],events)
    assert delayed['events'][0]['delay_calendar_days']==2
    unavailable=score([{'date':p['date'],'detected':None} for p in trace],events)
    assert unavailable['tn']==unavailable['fn']==0 and unavailable['unavailable_events']==1
    assert unavailable['event_detection_rate']['value'] is None
    assert score(trace,[])['event_detection_rate']['value'] is None


def test_event_window_excludes_outside_detections():
    trace=[{'date':d['date'],'detected':v} for d,v in zip(days([1]*5),[True,False,False,False,True])]
    r=score(trace,[{'event_id':'a','start_date':'2030-01-02','end_date':'2030-01-04'}])
    assert r['events'][0]['detected'] is False
    assert r['events'][0]['delay_calendar_days'] is None and r['fp']==2


def test_calendar_validation():
    rows=days([1,2,3,4]);rows.pop(1)
    with pytest.raises(ValueError):run(rows,config('z'))


def test_frozen_benchmark_reproducibility_and_split_separation():
    a=generate();b=generate();assert a==b
    observations,labels,configs=load()
    assert len(observations['scenarios'])==22 and len(configs)==8
    assert observations['scenarios']==[{k:v for k,v in s.items() if k!='events'} for s in a['scenarios']]
    assert labels['scenarios']=={s['scenario_id']:s['events'] for s in a['scenarios']}
    dev=[s for s in a['scenarios'] if s['split']=='development'];evaluation=[s for s in a['scenarios'] if s['split']=='evaluation']
    assert {s['seed'] for s in dev}.isdisjoint({s['seed'] for s in evaluation})
    assert all(s['days']!=t['days'] for s,t in zip(dev,evaluation) if s['kind']!='zero_variance')
    assert dev[-1]['days']==evaluation[-1]['days']  # Deterministic edge fixture, not independent random evidence.
    assert 'labels' not in observations and all('events' not in s for s in observations['scenarios'])
    assert len(json.loads((DIRECTORY/'manifest.json').read_text())['files_sha256'])==3


def test_complete_results_reproducibility_and_accounting():
    files=build();assert files==build()
    assert all((OUTPUT/name).read_bytes()==content for name,content in files.items())
    results=json.loads(files['results.json'])['results']
    assert len(results)==22*8
    for r in results:
        assert r['tp']+r['fp']+r['tn']+r['fn']+r['unavailable_days']==180
        assert r['evaluable_days']==r['tp']+r['fp']+r['tn']+r['fn']
        assert r['precision']['denominator']==r['tp']+r['fp']
        assert r['recall']['denominator']==r['tp']+r['fn']
    for name,data in files.items():
        if name.endswith('.svg'):ET.fromstring(data)
