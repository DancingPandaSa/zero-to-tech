"""Controlled anomaly methods: --freeze, then run; --check compares output bytes."""
import argparse
import hashlib
import json
from .freeze import ROOT, DIRECTORY, encoded, freeze, load

OUTPUT=ROOT/'docs/surveillance/phase-5.4'


def build():
    from .algorithms import run
    from .evaluation import score
    from .visualization import figures
    from .report import report
    benchmark,labels,configs=load()
    previous={'baseline_configurations':json.loads((ROOT/'docs/surveillance/phase-5.2/comparison.json').read_text()),
        'lag_records_reviewed':len(json.loads((ROOT/'docs/surveillance/phase-5.3/results.json').read_text())['results']),
        'previous_reconciliation_passed':json.loads((ROOT/'docs/surveillance/phase-5.3/reconciliation.json').read_text())['passed']}
    assert len(previous['baseline_configurations'])==60 and previous['lag_records_reviewed']==10440
    results=[];traces={}
    for scenario in benchmark['scenarios']:
        sid=scenario['scenario_id']
        traces[sid]={}
        for config in configs:
            trace=run(scenario['days'],config)
            traces[sid][config['id']]=trace
            results.append({'scenario_id':sid,'split':scenario['split'],'kind':scenario['kind'],
                'configuration':config,**score(trace,labels['scenarios'][sid])})
    files=figures(benchmark,labels,configs,traces,results)
    files.update({'results.json':encoded({'synthetic':True,'controlled_benchmark_only':True,'results':results}),
        'traces.json':encoded({'synthetic':True,'traces':traces}), 'previous-research-review.json':encoded(previous),
        'report.md':report(results,configs).encode()})
    paths=list(DIRECTORY.glob('*.json'))+list((ROOT/'backend/research/anomalies').glob('*.py'))
    files['manifest.json']=encoded({'synthetic':True,'inputs_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)},
        'outputs_sha256':{n:hashlib.sha256(b).hexdigest() for n,b in files.items()}})
    return files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--freeze',action='store_true')
    group.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if args.freeze:
        freeze()
        return
    files=build()
    if args.check:
        for name,content in files.items():
            if (OUTPUT/name).read_bytes()!=content:
                raise ValueError('Reproducibility mismatch: '+name)
    else:
        OUTPUT.mkdir(parents=True,exist_ok=True)
        for name,content in files.items():
            (OUTPUT/name).write_bytes(content)
    print(f'PASS: {len(files)} controlled-benchmark artifacts; mode={"check" if args.check else "write"}')


if __name__=='__main__':
    main()
