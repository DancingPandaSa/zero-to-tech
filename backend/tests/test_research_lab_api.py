"""Exact source-to-API selections, integrity failures and read-only contracts."""
import json
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from main import app
from repositories import research_lab_repository as repository

ROOT=Path(__file__).resolve().parents[2]
client=TestClient(app)


def get(section,**query):
    r=client.get('/api/research/lab/'+section,params=query,headers={'X-Request-ID':'research-lab-test'})
    assert r.status_code==200,r.text
    body=r.json()
    assert body['request_id']=='research-lab-test'
    assert body['metadata']['synthetic'] is True
    assert '/Users/' not in r.text
    return body['data']


def test_catalog_preserves_every_configuration_record_and_scenario():
    data=get('catalog')
    assert len(data['baseline_configurations'])==60
    assert data['lag_record_count']==10440
    assert len(data['scenarios'])==22 and len(data['method_configurations'])==8
    assert data['baseline_configurations']==repository.artifact('baseline_comparison')
    assert {s['split'] for s in data['scenarios']}=={'development','evaluation'}


def test_explorer_all_series_coverage_denominators_and_nulls():
    for key,expected in repository.artifact('descriptive')['series'].items():
        data=get('explorer',series=key)
        assert data['series']==expected
        assert len(data['dates'])==183
        assert [r['measure']['value'] for r in data['measures']]==expected['values']
    data=get('explorer',series='symptom.fever.rate')
    zero=next(r for r in data['measures'] if r['date']=='2026-06-15')
    assert zero['measure']['value'] is None and zero['measure']['denominator']==0
    assert data['overview']['patients']==600 and data['overview']['encounters']==900


def test_every_baseline_configuration_matches_frozen_points():
    for source in repository.artifact('baseline_comparison'):
        data=get('baseline',series=source['series'],window=source['window'],multiplier=source['multiplier'])
        assert data['comparison']==source
        assert data['points']==repository.artifact('baselines')['series'][source['series']]['windows'][str(source['window'])]


def test_all_lag_records_accessible_and_convention_preserved():
    source=repository.artifact('lag')['results']
    groups={(r['symptom'],r['laboratory'],r['mode']) for r in source}
    total=0
    for symptom,lab,mode in groups:
        basis='availability' if lab.startswith('notification.') else 'collection'
        data=get('time-machine',series=symptom,pathogen=lab.split('.')[1],measure=lab.split('.')[2] if basis=='collection' else 'positive_patients',date_basis=basis,mode=mode)
        expected=[r for r in source if r['symptom']==symptom and r['laboratory']==lab and r['mode']==mode]
        assert data['curve']==expected
        assert len(data['heatmap'])==30
        for cell in data['heatmap']:
            source_cell=next(r for r in source if r['symptom']==cell['symptom'] and r['laboratory']==('notification.'+cell['pathogen']+'.first_positive_items' if basis=='availability' else 'laboratory.'+cell['pathogen']+'.'+lab.split('.')[2]) and r['mode']==mode and r['lag']==0)
            assert cell['value']==source_cell['pearson'] and cell['n_pairs']==source_cell['n_pairs']
        total+=len(data['curve'])
    assert total==10440
    for lag,expected_day in [(1,'2026-06-02'),(-1,'2026-05-31')]:
        data=get('time-machine',lag=lag)
        assert data['overlay'][0]['laboratory_date']==expected_day
        expected=next(r for r in source if r['symptom']=='symptom.fever.patients' and r['laboratory']=='laboratory.COVID19.positive_patients' and r['lag']==lag and r['mode']=='raw')
        assert data['current']==expected
        assert sum(p['symptom'] is not None and p['laboratory'] is not None for p in data['overlay'])==expected['n_pairs']
        assert sum(b['count'] for b in data['delay_bins'])==data['delay_summary']['n_available']


def test_every_benchmark_result_and_trace_remains_exact():
    for source in repository.artifact('anomalies')['results']:
        data=get('anomaly',scenario_id=source['scenario_id'],configuration_id=source['configuration']['id'])
        assert data['evaluation']==source
        assert data['trace']==repository.artifact('traces')['traces'][source['scenario_id']][source['configuration']['id']]
        assert len(data['comparisons'])==8
        assert data['scenario']['split']==source['split']
    zero=get('anomaly',scenario_id='evaluation-zero_variance',configuration_id='ewma_w28_l02')
    assert zero['evaluation']['event_detection_rate']['value'] is None
    assert zero['evaluation']['tn']==0 and zero['evaluation']['unavailable_days']==180


@pytest.mark.parametrize('section,query',[('explorer',{'series':'../../secret'}),('baseline',{'window':13}),('time-machine',{'lag':15}),('anomaly',{'scenario_id':'bad'}),('catalog',{'filename':'/etc/passwd'})])
def test_invalid_selection_is_explicit_without_file_access(section,query):
    assert client.get('/api/research/lab/'+section,params=query).status_code==422


def test_artifact_integrity_failure_returns_standard_503(monkeypatch,tmp_path):
    repository.artifact.cache_clear()
    folder=tmp_path/'docs/surveillance/phase-5.1';folder.mkdir(parents=True)
    (folder/'manifest.json').write_text(json.dumps({'output_sha256':{'audit.json':'invalid'}}))
    (folder/'audit.json').write_text('{}')
    with monkeypatch.context() as scoped:
        scoped.setattr(repository,'ROOT',tmp_path)
        r=client.get('/api/research/lab/explorer')
        assert r.status_code==503 and r.json()['error']['code']=='RESEARCH_ARTIFACT_UNAVAILABLE'
        assert str(tmp_path) not in r.text
    repository.artifact.cache_clear()
