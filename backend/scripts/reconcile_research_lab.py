"""Reproduce read-only source/API evidence; writes only Phase 5.5 review outputs."""
import json
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
from repositories import research_lab_repository as repository

ROOT=Path(__file__).resolve().parents[2]


def main():
    client=TestClient(app)
    cases=[('catalog',{}),('explorer',{'series':'symptom.fever.patients'}),('baseline',{'window':28,'multiplier':2}),
           ('time-machine',{'lag':1}),('anomaly',{'scenario_id':'evaluation-zero_variance','configuration_id':'ewma_w28_l02'}),
           ('anomaly',{'scenario_id':'development-spike','configuration_id':'cusum_w28_k05_h4'})]
    examples=[]
    for section,query in cases:
        response=client.get('/api/research/lab/'+section,params=query,headers={'X-Request-ID':'phase55-reconciliation'})
        assert response.status_code==200,response.text
        examples.append({'path':'/api/research/lab/'+section,'query':query,'response':response.json()})
    catalog,explorer,baseline,time,anomaly,development=[r['response']['data'] for r in examples]
    assert len(catalog['baseline_configurations'])==60 and catalog['lag_record_count']==10440
    assert len(catalog['scenarios'])==22 and len(catalog['method_configurations'])==8
    first=repository.artifact('daily')['days'][0]['symptoms']['fever']['patients']['value']
    assert explorer['series']['values'][0]==first
    b=next(r for r in repository.artifact('baseline_comparison') if r['series']=='symptom.fever.patients' and r['window']==28 and r['multiplier']==2)
    assert baseline['comparison']==b
    lag=next(r for r in repository.artifact('lag')['results'] if r['symptom']=='symptom.fever.patients' and r['laboratory']=='laboratory.COVID19.positive_patients' and r['mode']=='raw' and r['lag']==1)
    assert time['current']==lag and len(time['heatmap'])==30
    assert sum(p['symptom'] is not None and p['laboratory'] is not None for p in time['overlay'])==lag['n_pairs']
    assert time['overlay'][0]['laboratory_date']=='2026-06-02'
    a=next(r for r in repository.artifact('anomalies')['results'] if r['scenario_id']=='evaluation-zero_variance' and r['configuration']['id']=='ewma_w28_l02')
    assert anomaly['evaluation']==a and development['scenario']['split']=='development'
    evidence={'synthetic':True,'passed':True,'catalog':{'baseline_configurations':60,'lag_records':10440,'scenarios':22,'method_configurations':8},
        'examples':{'first_fever_value':first,'baseline_28_day_h2':b,'lag_plus_one':lag,'unavailable_benchmark':a},
        'chart_fields':{'explorer':'series.values[0]','baseline':['points[].value','points[].mean','points[].thresholds[2].upper'],
                        'time_machine':['current.pearson','current.n_pairs','overlay[].laboratory_date'],'anomaly':'evaluation.*'},
        'browser_reconciliation':{'baseline_28_day':'5 / 62; 121 unavailable','time_lag_plus_one':'Pearson -0.0201; n=161; first lab date 2026-06-02'},
        'full_responses':'api-examples.json','census_test':'test_research_lab_api.py checks all 31 explorer series, 60 baselines, 10440 lag records and 176 benchmark results.'}
    output=ROOT/'docs/surveillance/phase-5.5';output.mkdir(parents=True,exist_ok=True)
    for name,data in [('api-examples.json',examples),('reconciliation.json',evidence)]:
        (output/name).write_text(json.dumps(data,indent=2)+'\n')
    print('PASS: frozen source/API equality, exact lag alignment and unavailable metrics.')


if __name__=='__main__':
    main()
