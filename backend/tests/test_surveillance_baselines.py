"""Statistical boundary and source preservation regression tests."""
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
import pytest
from research.baselines.statistics import baseline, evaluate, summarize
from research.baselines.__main__ import build, OUTPUT
from research.surveillance.analysis import rate_measure, count_measure


def test_known_statistics_and_current_future_exclusion():
    r = baseline([1, 2, 3, 4, 999], 4, 4)
    assert r['mean'] == r['median'] == 2.5
    assert r['sample_sd'] == pytest.approx(math.sqrt(5/3))
    assert r['z_score'] == pytest.approx(996.5/math.sqrt(5/3))
    assert baseline([1, 2, 3, 4, -999, 5000], 4, 4)['mean'] == 2.5


def test_calendar_boundaries_and_short_history():
    p = evaluate(['a', 'b', 'c', 'd'], [1000, 1, 3, 99], 2)[3]
    assert (p['history_start'], p['history_end'], p['mean']) == ('b', 'c', 2)
    assert baseline([1, 2, 3], 1, 2)['reason'] == 'insufficient_history'


@pytest.mark.parametrize('coverage', ['partial', 'missing', 'unknown'])
def test_coverage(coverage):
    value = count_measure(3, coverage)['value']
    assert value is None
    assert baseline([1, value, 2], 2, 2)['reason'] == 'incomplete_history'


def test_zero_sd_and_exact_threshold():
    r = baseline([0, 0, 0], 2, 2)
    assert r['z_score'] is None and r['z_unavailable_reason'] == 'zero_sd'
    assert r['thresholds']['2'] == {'upper': 0, 'exceeded': False}
    assert baseline([0, 0, 1], 2, 2)['thresholds']['2']['exceeded'] is True
    assert baseline([1, 3, 2+2*math.sqrt(2)], 2, 2)['thresholds']['2']['exceeded'] is False


def test_denominator_and_current_unavailable():
    value = rate_measure(0, 0, 'complete')['value']
    assert value is None
    r = baseline([1, 3, value], 2, 2)
    assert r['mean'] == 2 and r['z_score'] is None
    assert r['thresholds']['3']['exceeded'] is None
    assert summarize(evaluate(['a', 'b', 'c'], [1, 3, value], 2), 3)['exceedance_proportion'] is None


@pytest.mark.parametrize('window', [0, 1])
def test_invalid_window(window):
    with pytest.raises(ValueError):
        baseline([1, 2], 1, window)


def test_reproducibility_source_and_configurations():
    files = build()
    assert files == build()
    assert all((OUTPUT/name).read_bytes() == data for name, data in files.items())
    proof = json.loads(files['reconciliation.json'])
    assert proof['passed'] and proof['all_calendar_days_checked'] == 183
    configs = json.loads(files['comparison.json'])
    assert len(configs) == 60
    for c in configs:
        assert c['evaluable_days']+c['unavailable_days'] == 183
        assert c['exceedances'] <= c['evaluable_days']
    for name, data in files.items():
        if name.endswith('.svg'):
            ET.fromstring(data)
    prior = json.loads((Path(__file__).resolve().parents[2]/'docs/surveillance/phase-5.1/daily-series.json').read_text())['days']
    assert [r['symptoms'] for r in json.loads(files['source-measures.json'])] == [r['symptoms'] for r in prior]
