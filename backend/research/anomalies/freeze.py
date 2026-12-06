"""Freeze benchmark and parameters before evaluation; explicit separate CLI step."""
import hashlib
import json
from pathlib import Path
from .benchmark import generate
from .configuration import CONFIGURATIONS

ROOT=Path(__file__).resolve().parents[3]
DIRECTORY=ROOT/'backend/research/data/anomaly_benchmark/v1'


def encoded(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def source_hashes():
    folder=Path(__file__).parent
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.glob('*.py')) if p.name in ('algorithms.py','benchmark.py','configuration.py','labels.py')}


def freeze():
    if DIRECTORY.exists():
        raise ValueError('Benchmark already frozen; will not overwrite.')
    data=generate()
    files={'observations.json':encoded({'synthetic':True,'version':data['benchmark_version'],
        'scenarios':[{k:v for k,v in s.items() if k!='events'} for s in data['scenarios']]}),
        'labels.json':encoded({'synthetic':True,'scenarios':{s['scenario_id']:s['events'] for s in data['scenarios']}}),
        'configurations.json':encoded(CONFIGURATIONS)}
    manifest={'synthetic':True,'benchmark_version':data['benchmark_version'],'seeds':data['split_seeds'],
        'stage':'Frozen before any scoring; no held-out parameter selection',
        'configuration_source_sha256':source_hashes(),
        'files_sha256':{n:hashlib.sha256(b).hexdigest() for n,b in files.items()}}
    DIRECTORY.mkdir(parents=True)
    for name,content in files.items():
        (DIRECTORY/name).write_bytes(content)
    (DIRECTORY/'manifest.json').write_bytes(encoded(manifest))
    print('PASS: benchmark, labels and 8 configurations frozen; no scoring performed.')


def load():
    manifest=json.loads((DIRECTORY/'manifest.json').read_text())
    if manifest['configuration_source_sha256']!=source_hashes():
        raise ValueError('Frozen generation/algorithm/configuration code changed; no evaluation permitted.')
    for name,digest in manifest['files_sha256'].items():
        if hashlib.sha256((DIRECTORY/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Frozen benchmark hash mismatch: '+name)
    return tuple(json.loads((DIRECTORY/name).read_text()) for name in ('observations.json','labels.json','configurations.json'))
