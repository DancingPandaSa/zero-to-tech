"""Allowlisted, hash-verified precomputed artifacts. No research code executes here."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    'audit': ('phase-5.1','audit.json'), 'daily': ('phase-5.1','daily-series.json'),
    'descriptive': ('phase-5.1','descriptive-statistics.json'),
    'baselines': ('phase-5.2','analysis.json'), 'baseline_comparison': ('phase-5.2','comparison.json'),
    'lag': ('phase-5.3','results.json'), 'prepared': ('phase-5.3','prepared-series.json'),
    'delays': ('phase-5.3','reporting-evidence.json'),
    'anomalies': ('phase-5.4','results.json'), 'traces': ('phase-5.4','traces.json'),
}


@lru_cache(maxsize=16)
def artifact(key):
    phase,name = FILES[key]
    folder = ROOT/'docs/surveillance'/phase
    manifest = json.loads((folder/'manifest.json').read_text())
    expected = (manifest.get('output_sha256') or manifest.get('outputs_sha256') or manifest.get('outputs'))[name]
    data = (folder/name).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Research artifact integrity check failed.')
    return json.loads(data)


@lru_cache(maxsize=1)
def benchmark():
    folder = ROOT/'backend/research/data/anomaly_benchmark/v1'
    manifest = json.loads((folder/'manifest.json').read_text())
    output = {}
    for name,digest in manifest['files_sha256'].items():
        data = (folder/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('Frozen benchmark integrity check failed.')
        output[name] = json.loads(data)
    return output
