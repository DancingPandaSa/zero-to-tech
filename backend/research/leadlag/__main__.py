"""Reproduce offline research: python -m research.leadlag [--check]."""
import argparse
import hashlib
import json
from pathlib import Path
from repositories.surveillance_repository import SurveillanceRepository
from research.surveillance.audit import reconciliation, source_audit
from research.surveillance.charts import delay_figure
from .preparation import prepare
from .statistics import LAGS, MIN_PAIRS, aligned_pairs, correlate
from .visualization import figures, interactive
from .report import report

ROOT=Path(__file__).resolve().parents[3]
OUTPUT=ROOT/'docs/surveillance/phase-5.3'


def encoded(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def build():
    repository=SurveillanceRepository.load()
    rows,dates,series,evidence,delays=prepare(repository)
    results=[]
    for symptom,entry in series.items():
        if not symptom.startswith('symptom.'):
            continue
        for lab,target in (series|evidence).items():
            if lab.startswith('symptom.'):
                continue
            for mode in ('raw','trailing7','difference1'):
                for lag in LAGS:
                    results.append({'symptom':symptom,'laboratory':lab,'mode':mode,'lag':lag,
                        'evidence':'observed_notifications_only' if lab.startswith('notification.') else 'complete_feed_source_snapshot',
                        **correlate(aligned_pairs(dates,entry['modes'][mode],target['modes'][mode],lag))})
    auto=[{'series':key,'mode':mode,'lag':lag,**correlate(aligned_pairs(dates,values,values,lag))}
        for key,entry in series.items() for mode,values in entry['modes'].items() for lag in (1,7)]
    prior_path=ROOT/'docs/surveillance/phase-5.2/comparison.json'
    prior=json.loads(prior_path.read_text())
    if len(prior)!=60:
        raise ValueError('Expected all 60 previous configurations.')
    proof=reconciliation(repository,rows)
    audit=source_audit(repository,rows,[])
    files=figures(dates,series,results)
    files.update({'results.json':encoded({'synthetic':True,'minimum_pairs':MIN_PAIRS,'lag_definition':'corr(symptom(t), lab(t+k)); positive k means symptoms precede labs','results':results}),
        'prepared-series.json':encoded({'synthetic':True,'dates':dates,'snapshot_at':repository.dataset.manifest.snapshot_at.isoformat(),'series':series,'observed_notification_evidence':evidence}),
        'source-measures.json':encoded({'synthetic':True,'days':rows}),'reporting-evidence.json':encoded(delays),
        'autocorrelation.json':encoded({'synthetic':True,'results':auto}),'reconciliation.json':encoded(proof),
        'phase-5.2-configurations.json':encoded(prior),'report.md':report(results,delays),
        'reporting-delays.svg':delay_figure(audit),'interactive.html':interactive(dates,series,evidence,results)})
    links=''.join(f'<li><a href="{name}">{name}</a></li>' for name in files if name.endswith('.svg') or name=='interactive.html')
    files['charts.html']=('<!doctype html><html lang="en"><meta charset="utf-8"><title>Lead-lag figures</title><h1>Synthetic retrospective research</h1><p>No early-warning capability established.</p><ul>'+links+'</ul></html>').encode()
    paths=[prior_path]
    for folder in ('backend/research/leadlag','backend/research/surveillance','backend/data/surveillance','backend/data/surveillance_coverage/v1'):
        paths.extend(p for p in (ROOT/folder).iterdir() if p.suffix in ('.py','.json'))
    paths.extend(ROOT/'backend/services'/n for n in ('surveillance_service.py','surveillance_validation.py','surveillance_coverage.py'))
    files['manifest.json']=encoded({'synthetic':True,'input_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)},'output_sha256':{n:hashlib.sha256(b).hexdigest() for n,b in files.items()}})
    return files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    files=build()
    if args.check:
        for name,data in files.items():
            if (OUTPUT/name).read_bytes()!=data:
                raise ValueError('Reproducibility mismatch: '+name)
    else:
        OUTPUT.mkdir(parents=True,exist_ok=True)
        for name,data in files.items():
            (OUTPUT/name).write_bytes(data)
    print(f'PASS: {len(files)} synthetic lead-lag artifacts; mode={"check" if args.check else "write"}')


if __name__=='__main__':
    main()
