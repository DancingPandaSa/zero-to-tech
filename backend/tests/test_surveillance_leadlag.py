"""Calendar/statistical examples are teaching fixtures, not research findings."""
from datetime import date, timedelta
import json
import random
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET
import pytest
from research.leadlag.statistics import aligned_pairs, correlate, pearson, ranks, difference
from research.leadlag.__main__ import build, OUTPUT
from research.surveillance.analysis import rolling_mean


def calendar(n):
    return [(date(2026,1,1)+timedelta(days=i)).isoformat() for i in range(n)]


def test_known_lead_lag_and_reverse_convention():
    rng=random.Random(53)
    x=[rng.random() for _ in range(60)]
    y=[None,None]+x[:-2]
    positive=correlate(aligned_pairs(calendar(60),x,y,2))
    negative=correlate(aligned_pairs(calendar(60),y,x,-2))
    assert positive['n_pairs']==negative['n_pairs']==58
    assert positive['pearson']==pytest.approx(1)
    assert negative['spearman']==pytest.approx(1)
    assert abs(correlate(aligned_pairs(calendar(60),x,y,0))['pearson']) < .9


def test_missing_dates_are_not_compressed():
    dates=['2026-01-01','2026-01-03','2026-01-04']
    assert aligned_pairs(dates,[1,2,3],[4,5,6],1)==[('2026-01-03','2026-01-04',2,6)]
    assert aligned_pairs(dates,[1,None,3],[4,5,None],0)==[('2026-01-01','2026-01-01',1,4)]
    assert difference(dates,[1,2,3])==[None,None,1]


def test_pearson_ranks_ties_and_spearman():
    assert pearson([1,2,3],[6,4,2])==pytest.approx(-1)
    assert pearson([1,4,2,8],[3,2,5,10])==pytest.approx(statistics.correlation([1,4,2,8],[3,2,5,10]))
    assert ranks([1,2,2,4])==[1,2.5,2.5,4]
    pairs=[('a','a',x,y) for x,y in zip([1,2,2,4],[4,3,3,1])]
    assert correlate(pairs,minimum=4)['spearman']==pytest.approx(-1)


def test_minimum_and_constant_series():
    pairs=[('a','a',1,i) for i in range(30)]
    assert correlate(pairs[:29])['reason']=='insufficient_pairs'
    assert correlate(pairs)['reason']=='constant_series'
    assert correlate(pairs)['pearson'] is None
    assert correlate([])['n_pairs']==0


def test_trailing_window_boundaries_and_gaps():
    assert rolling_mean(list(range(8)))==[None]*6+[3,4]
    assert rolling_mean([0]*7)==[None]*6+[0]
    assert rolling_mean([1,None]+[2]*7)[-2:]==[None,2]


def test_invalid_inputs():
    with pytest.raises(ValueError):
        aligned_pairs(['a','a'],[1,2],[3,4],0)
    with pytest.raises(ValueError):
        pearson([1],[2])
    with pytest.raises(ValueError):
        correlate([],1)


def test_research_source_reconciliation_revisions_and_reproducibility():
    files=build()
    assert files==build()
    assert all((OUTPUT/name).read_bytes()==data for name,data in files.items())
    proof=json.loads(files['reconciliation.json'])
    assert proof['passed'] and proof['all_calendar_days_checked']==183
    assert len(proof['historical_correction_examples'])==2
    root=Path(__file__).resolve().parents[2]
    previous=json.loads((root/'docs/surveillance/phase-5.1/daily-series.json').read_text())['days']
    assert json.loads(files['source-measures.json'])['days']==previous
    old=json.loads((root/'docs/surveillance/phase-5.2/comparison.json').read_text())
    assert json.loads(files['phase-5.2-configurations.json'])==old and len(old)==60
    results=json.loads(files['results.json'])['results']
    assert len(results)==10*12*3*29
    assert {r['lag'] for r in results}==set(range(-14,15))
    for r in results:
        assert r['n_pairs']<=183-abs(r['lag'])
        if r['reason']:
            assert r['pearson'] is None and r['spearman'] is None
        else:
            assert r['n_pairs']>=30 and -1<=r['pearson']<=1 and -1<=r['spearman']<=1
    raw=json.loads((root/'backend/data/surveillance/laboratory_results.json').read_text())
    events=json.loads(files['reporting-evidence.json'])['events']
    for event in events:
        source=sorted([r for r in raw if r['result_id']==event['result_id'] and r['status'] in ('final','corrected')],key=lambda r:r['revision'])
        assert event['result_record_id']==source[0]['result_record_id']
        assert event['value']==source[0]['value']
    fixed=next(e for e in events if e['result_id']=='SYN-SW-R00001')
    assert len(fixed['revisions'])==2 and fixed['value']!=fixed['revisions'][-1]['value']
    prepared=json.loads(files['prepared-series.json'])
    for key,entry in prepared['observed_notification_evidence'].items():
        assert set(entry['complete_values'])=={None}
        target=key.split('.')[1]
        expected=[sum(e['pathogen']==target and e['availability_date']==d and e['value']=='positive' for e in events) for d in prepared['dates']]
        assert entry['modes']['raw']==expected
    for name,data in files.items():
        if name.endswith('.svg'):
            ET.fromstring(data)
