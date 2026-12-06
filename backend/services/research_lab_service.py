"""Select frozen results for display; no fitting, scoring or source mutation."""
from datetime import date, timedelta
import hashlib
import logging
from errors import ApiError
from repositories import research_lab_repository as repository
from schemas.research_lab import LabQuery

NOTICE = 'Synthetic educational research only. No validated clinical prediction, forecasting or outbreak early-warning capability.'
DEFINITIONS = [
    'Symptoms: visit-date distinct patients; rates divide by definitely evaluated patients. Overlapping symptoms are not additive.',
    'Laboratory collection dates: latest source-snapshot revisions. Test positivity uses positive / positive-or-negative target-result items, not patient prevalence.',
    'Null means unavailable. Partial, missing and unknown coverage never become zero. Trailing averages require seven supported calendar days.',
    'Positive lag k pairs symptom t with laboratory t+k. Correlation does not establish causation or forecasting accuracy.',
    'Availability-date first-positive notifications are observed target-result messages only, not complete daily patient totals.',
    'Benchmark point metrics exclude unavailable decisions. Event windows include labelled start through end only; delay is calendar days to first within-event detection.',
]


def selected(mapping, key):
    if key not in mapping:
        raise ApiError(422,'INVALID_RESEARCH_SELECTION','The selected research identifier is not available.')
    return mapping[key]


def _catalog():
    descriptive=repository.artifact('descriptive')['series']
    baseline=repository.artifact('baselines')['series']
    data=repository.benchmark()
    return {'sections':['explorer','baseline','time-machine','anomaly'],
        'explorer_series':[{'id':k,'label':v['label'],'unit':v['unit']} for k,v in descriptive.items()],
        'symptom_series':[{'id':k,'label':v['label'],'unit':v['unit']} for k,v in baseline.items()],
        'baseline_configurations':repository.artifact('baseline_comparison'),
        'lag_record_count':len(repository.artifact('lag')['results']),
        'scenarios':[{'id':s['scenario_id'],'split':s['split'],'kind':s['kind']} for s in data['observations.json']['scenarios']],
        'method_configurations':data['configurations.json']}


def _explorer(q):
    audit=repository.artifact('audit');catalog=repository.artifact('descriptive')['series']
    entry=selected(catalog,q.series)
    return {'overview':audit['source_validation']['profile'],'period':audit['date_semantics'],
        'coverage':{'symptom':audit['symptom_coverage_days'],'laboratory':audit['laboratory_coverage_days']},
        'series_id':q.series,'series':entry,'dates':[r['date'] for r in repository.artifact('daily')['days']],
        'measures':[{ 'date':r['date'],'coverage':r['symptom_coverage'] if entry['path'][0]=='symptoms' else r['laboratory_coverage'],'measure':_leaf(r,entry['path']) } for r in repository.artifact('daily')['days']],
        'symptom_distributions':[{'id':k,'description':v['description']} for k,v in catalog.items() if k.startswith('symptom.') and k.endswith('.patients')]}


def _leaf(row,path):
    for key in path:
        row=row[key]
    return row


def _baseline(q):
    entry=selected(repository.artifact('baselines')['series'],q.series)
    points=entry['windows'][str(q.window)]
    comparison=next(r for r in repository.artifact('baseline_comparison') if r['series']==q.series and r['window']==q.window and r['multiplier']==q.multiplier)
    return {'series_id':q.series,'label':entry['label'],'unit':entry['unit'],'window':q.window,'multiplier':q.multiplier,
        'points':points,'comparison':comparison}


def _time(q):
    prepared=repository.artifact('prepared');series=prepared['series'];evidence=prepared['observed_notification_evidence']
    symptom=selected(series,q.series)
    if not q.series.startswith('symptom.'):
        raise ApiError(422,'INVALID_RESEARCH_SELECTION','Select a symptom count or rate.')
    lab_key=f'laboratory.{q.pathogen}.{q.measure}' if q.date_basis=='collection' else f'notification.{q.pathogen}.first_positive_items'
    lab=selected(series|evidence,lab_key)
    records=repository.artifact('lag')['results']
    curve=[r for r in records if r['symptom']==q.series and r['laboratory']==lab_key and r['mode']==q.mode]
    current=next(r for r in curve if r['lag']==q.lag)
    dates=prepared['dates'];lookup=dict(zip(dates,lab['modes'][q.mode]))
    overlay=[{'date':d,'laboratory_date':(date.fromisoformat(d)+timedelta(days=q.lag)).isoformat(),
        'symptom':symptom['modes'][q.mode][i], 'laboratory':lookup.get((date.fromisoformat(d)+timedelta(days=q.lag)).isoformat())} for i,d in enumerate(dates)]
    heatmap=[{'symptom':r['symptom'],'pathogen':r['laboratory'].split('.')[1],'value':r[q.method],'n_pairs':r['n_pairs']}
        for r in records if r['mode']==q.mode and r['lag']==q.lag and r['laboratory'] in
        ([f'laboratory.{p}.{q.measure}' for p in ('COVID19','FLU_A','FLU_B')] if q.date_basis=='collection' else [f'notification.{p}.first_positive_items' for p in ('COVID19','FLU_A','FLU_B')])]
    delay=repository.artifact('delays')
    return {'current':current,'method':q.method,'curve':curve,'overlay':overlay,'heatmap':heatmap,
        'symptom_label':symptom['label'],'symptom_unit':symptom['unit'],'laboratory_label':lab['label'],'laboratory_unit':lab['unit'],
        'date_basis':q.date_basis,'mode':q.mode,'minimum_pairs':repository.artifact('lag')['minimum_pairs'],'delay_summary':delay['first_finalized_delay_hours'],
        'delay_bins':[{'start':i*12,'end':(i+1)*12,'count':sum(i*12<=e['delay_hours']<(i+1)*12 for e in delay['events'])} for i in range(8)],
        'delay_values':[r['delay_hours'] for r in delay['events']],
        'right_edge_notifications':delay['right_edge_notifications_outside_visit_period']}


def _anomaly(q):
    data=repository.benchmark()
    scenarios={s['scenario_id']:s for s in data['observations.json']['scenarios']}
    scenario=selected(scenarios,q.scenario_id)
    config=selected({c['id']:c for c in data['configurations.json']},q.configuration_id)
    traces=selected(repository.artifact('traces')['traces'],q.scenario_id)
    result=next(r for r in repository.artifact('anomalies')['results'] if r['scenario_id']==q.scenario_id and r['configuration']['id']==q.configuration_id)
    return {'scenario':scenario,'configuration':config,'events':data['labels.json']['scenarios'][q.scenario_id],
        'trace':selected(traces,q.configuration_id),'evaluation':result,
        'comparisons':[r for r in repository.artifact('anomalies')['results'] if r['scenario_id']==q.scenario_id]}


SECTIONS={'catalog':(_catalog,[]),'explorer':(_explorer,['audit','daily','descriptive']),
    'baseline':(_baseline,['baselines','baseline_comparison']), 'time-machine':(_time,['lag','prepared','delays']),
    'anomaly':(_anomaly,['anomalies','traces'])}


def response(section,q,request_id):
    try:
        handler,keys=SECTIONS[section]
        data=handler() if section=='catalog' else handler(q)
        provenance=[]
        for key in keys:
            phase,name=repository.FILES[key]
            digest=hashlib.sha256((repository.ROOT/'docs/surveillance'/phase/name).read_bytes()).hexdigest()
            provenance.append({'artifact':phase+'/'+name,'sha256':digest})
        if section in ('catalog','anomaly'):
            provenance.append({'artifact':'anomaly-benchmark-v1/manifest.json','sha256':hashlib.sha256((repository.ROOT/'backend/research/data/anomaly_benchmark/v1/manifest.json').read_bytes()).hexdigest()})
        return {'request_id':request_id,'metadata':{'phase':{'catalog':'5.1–5.4','explorer':'5.1','baseline':'5.2','time-machine':'5.3','anomaly':'5.4'}[section],
            'version':'controlled-anomalies-v1' if section=='anomaly' else 'surveillance-research-v1',
            'definitions':DEFINITIONS,'limitations':[NOTICE,'Retrospective symptom availability lacks verified ingestion history.','Frozen benchmark scores do not establish clinical performance.'],'provenance':provenance},'data':data}
    except ApiError:
        raise
    except (OSError,ValueError,KeyError,TypeError,StopIteration) as error:
        logging.getLogger('germ_lab.research_lab').exception('stage=load status=failed request_id=%s',request_id)
        raise ApiError(503,'RESEARCH_ARTIFACT_UNAVAILABLE','The versioned research artifact is unavailable or invalid.') from error
