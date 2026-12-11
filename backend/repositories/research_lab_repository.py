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
def _artifact_snapshot(root, key):
    phase,name = FILES[key]
    folder = root/'docs/surveillance'/phase
    manifest = json.loads((folder/'manifest.json').read_text())
    expected = (manifest.get('output_sha256') or manifest.get('outputs_sha256') or manifest.get('outputs'))[name]
    data = (folder/name).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Research artifact integrity check failed.')
    return json.loads(data), {'artifact': phase+'/'+name, 'sha256': expected}


@lru_cache(maxsize=2)
def _benchmark_snapshot(root):
    folder = root/'backend/research/data/anomaly_benchmark/v1'
    manifest_bytes = (folder/'manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    output = {}
    for name,digest in manifest['files_sha256'].items():
        data = (folder/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('Frozen benchmark integrity check failed.')
        output[name] = json.loads(data)
    provenance = [{'artifact': 'anomaly-benchmark-v1/manifest.json', 'sha256': hashlib.sha256(manifest_bytes).hexdigest()}]
    provenance.extend({'artifact': 'anomaly-benchmark-v1/'+name, 'sha256': digest} for name,digest in manifest['files_sha256'].items())
    return output, provenance


def artifact(key):
    """Data and provenance share validated bytes. Restart/reset to load a new bundle."""
    return _artifact_snapshot(ROOT, key)[0]


def artifact_provenance(key):
    return _artifact_snapshot(ROOT, key)[1]


def benchmark():
    return _benchmark_snapshot(ROOT)[0]


def benchmark_provenance():
    return _benchmark_snapshot(ROOT)[1]


def clear_cache():
    """Explicit process-local bundle replacement boundary; validates on next read."""
    _artifact_snapshot.cache_clear()
    _benchmark_snapshot.cache_clear()


# Retain the existing maintenance/test reset entry points.
artifact.cache_clear = clear_cache
benchmark.cache_clear = clear_cache
