"""Offline synthetic research: python -m research.baselines [--check]."""
import argparse
import hashlib
import json
from pathlib import Path
from repositories.surveillance_repository import SurveillanceRepository
from research.surveillance.analysis import research_days, series_catalog
from research.surveillance.audit import reconciliation
from research.surveillance.charts import document
from .statistics import WINDOWS, MULTIPLIERS, evaluate, summarize
from .figures import figures
from .report import report

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT/'docs/surveillance/phase-5.2'


def encoded(obj):
    return (json.dumps(obj, indent=2, allow_nan=False)+'\n').encode()


def build():
    repository = SurveillanceRepository.load()
    source = repository.dataset.manifest
    rows = research_days(repository, source.period_start, source.period_end, source.snapshot_at)
    catalog = series_catalog(rows)
    dates = [r['date'] for r in rows]
    series, comparison = {}, []
    for key, entry in catalog.items():
        if not key.startswith('symptom.'):
            continue
        windows = {str(w): evaluate(dates, entry['values'], w) for w in WINDOWS}
        series[key] = {'label': entry['label'], 'unit': entry['unit'], 'weekday': entry['day_of_week'], 'windows': windows}
        for w in WINDOWS:
            for k in MULTIPLIERS:
                comparison.append({'series': key, 'window': w, 'multiplier': k, **summarize(windows[str(w)], k)})
    files = figures(series)
    body = '<text class="note" x="24" y="76">Bar length: exceedances / evaluable days. Exact fractions and unavailable days at right.</text>'
    for i, c in enumerate(comparison):
        y = 106+i*22
        body += f'<text x="24" y="{y}" font-size="11">{c["series"]} {c["window"]}d +{c["multiplier"]}SD</text><rect x="390" y="{y-10}" width="{(c["exceedance_proportion"] or 0)*500}" height="12" fill="#245daf"/><text x="900" y="{y}" font-size="11">{c["exceedances"]}/{c["evaluable_days"]}; missing {c["unavailable_days"]}</text>'
    files['comparison.svg'] = document(1100, 1450, 'Candidate threshold comparison', 'All predeclared configurations, not outbreak probabilities.', body)
    files.update({'analysis.json': encoded({'synthetic': True, 'mode': 'retrospective_source_snapshot', 'snapshot_at': source.snapshot_at.isoformat(), 'series': series}),
                  'comparison.json': encoded(comparison), 'reconciliation.json': encoded(reconciliation(repository, rows)),
                  'source-measures.json': encoded([{'date': r['date'], 'coverage': r['symptom_coverage'], 'symptoms': r['symptoms']} for r in rows]),
                  'report.md': report(series, comparison).encode()})
    links = ''.join(f'<li><a href="{name}">{name}</a></li>' for name in files if name.endswith('.svg'))
    files['charts.html'] = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Synthetic baseline research</title><h1>Phase 5.2 figures</h1><p>Descriptive synthetic research only; no early-warning capability established.</p><ul>'+links+'</ul></html>').encode()
    paths = list((ROOT/'backend/research/baselines').glob('*.py')) + list((ROOT/'backend/data/surveillance').glob('*.json')) + list((ROOT/'backend/data/surveillance_coverage/v1').glob('*.json')) + list((ROOT/'backend/research/surveillance').glob('*.py'))
    files['manifest.json'] = encoded({'synthetic': True, 'inputs': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}, 'outputs': {n: hashlib.sha256(b).hexdigest() for n,b in files.items()}})
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    files = build()
    if args.check:
        for name, data in files.items():
            if (OUTPUT/name).read_bytes() != data:
                raise ValueError('Reproducibility mismatch: '+name)
    else:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (OUTPUT/name).write_bytes(data)
    print(f'PASS: {len(files)} artifacts; mode={"check" if args.check else "write"}')


if __name__ == '__main__':
    main()
