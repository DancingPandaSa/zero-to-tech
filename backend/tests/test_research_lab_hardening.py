"""Regression cases from the nine-finding independent review; no source mutation."""
import json
import shutil
from fastapi.testclient import TestClient
import pytest
from main import app
from repositories import research_lab_repository as repo

client=TestClient(app)


def request(section,**params):
    response=client.get('/api/research/lab/'+section,params=params)
    assert response.status_code==200,response.text
    return response.json()


def test_all_explorer_series_use_their_actual_feed():
    source=repo.artifact('daily')['days']
    for key in repo.artifact('descriptive')['series']:
        rows=request('explorer',series=key)['data']['measures']
        feed='laboratory_coverage' if key.startswith('laboratory.') else 'symptom_coverage'
        assert [r['coverage'] for r in rows]==[d[feed] for d in source],key


@pytest.mark.parametrize('day,status,value',[('2026-06-15','complete',0),('2026-07-12','missing',None),('2026-08-15','partial',None)])
def test_visit_feed_boundaries_keep_zero_distinct_from_unavailable(day,status,value):
    row=next(r for r in request('explorer',series='visits.patients')['data']['measures'] if r['date']==day)
    assert row['coverage']==status and row['measure']['value']==value


def test_warm_cache_provenance_stays_bound_and_reset_rejects_invalid_copy(monkeypatch,tmp_path):
    original=repo.ROOT;folder=tmp_path/'docs/surveillance/phase-5.1';folder.mkdir(parents=True)
    for name in ['manifest.json','audit.json','daily-series.json','descriptive-statistics.json']:
        shutil.copyfile(original/'docs/surveillance/phase-5.1'/name,folder/name)
    repo.artifact.cache_clear()
    try:
        with monkeypatch.context() as patch:
            patch.setattr(repo,'ROOT',tmp_path)
            first=request('explorer')
            changed=json.loads((folder/'daily-series.json').read_text());changed['days'][0]['symptoms']['fever']['patients']['value']=999
            (folder/'daily-series.json').write_text(json.dumps(changed))
            second=request('explorer')
            assert second['data']==first['data']
            assert second['metadata']['provenance']==first['metadata']['provenance']
            repo.artifact.cache_clear()
            assert client.get('/api/research/lab/explorer').status_code==503
    finally:
        repo.artifact.cache_clear()


def test_missing_benchmark_does_not_hide_available_sections(monkeypatch):
    monkeypatch.setattr(repo,'benchmark',lambda:(_ for _ in ()).throw(ValueError('Unavailable test benchmark')))
    body=request('catalog');data=body['data']
    assert data['section_availability']['anomaly']['status']=='unavailable'
    assert data['section_availability']['explorer']['status']=='available'
    assert data['section_availability']['baseline']['status']=='available'
    assert data['section_availability']['time-machine']['status']=='available'
    assert body['metadata']['availability']=='partial'
    assert request('explorer')['data']['overview']['patients']==600


def test_catalog_lists_all_contributing_validated_artifacts():
    body=request('catalog')
    names={p['artifact'] for p in body['metadata']['provenance']}
    assert 'phase-5.1/descriptive-statistics.json' in names
    assert 'phase-5.2/comparison.json' in names
    assert 'phase-5.3/results.json' in names
    assert 'anomaly-benchmark-v1/manifest.json' in names


def test_missing_lag_does_not_hide_other_phase_choices(monkeypatch):
    original=repo.artifact
    def load(key):
        if key=='lag':
            raise ValueError('Unavailable test lag artifact')
        return original(key)
    monkeypatch.setattr(repo,'artifact',load)
    body=request('catalog');data=body['data']
    assert data['section_availability']['time-machine']['status']=='unavailable'
    assert all(data['section_availability'][s]['status']=='available' for s in ('explorer','baseline','anomaly'))
    assert data['lag_record_count'] is None
    assert data['symptom_series'] and data['scenarios']
    assert 'phase-5.3/results.json' not in {p['artifact'] for p in body['metadata']['provenance']}


def test_repository_cache_keys_include_dataset_root(monkeypatch,tmp_path):
    repo.artifact('daily')
    monkeypatch.setattr(repo,'ROOT',tmp_path)
    with pytest.raises(OSError):
        repo.artifact('daily')
