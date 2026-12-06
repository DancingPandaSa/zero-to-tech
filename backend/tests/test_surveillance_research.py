"""Research-only statistics, temporal availability, source agreement and isolation."""
import csv
from datetime import date
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
from repositories.surveillance_repository import SurveillanceRepository
from research.surveillance.analysis import count_measure, describe, historical_views, rate_measure, research_days, rolling_mean, series_catalog
from research.surveillance.audit import reconciliation, source_audit
from research.surveillance.charts import daily_figures, delay_figure, historical_figures, path_segments
from research.surveillance.__main__ import ROOT, csv_bytes, validate_output


@pytest.fixture(scope='module')
def repository():
    return SurveillanceRepository.load()


@pytest.fixture(scope='module')
def rows(repository):
    source=repository.dataset.manifest
    return research_days(repository,source.period_start,source.period_end,source.snapshot_at)


@pytest.fixture(scope='module')
def historical(repository):
    return historical_views(repository)


@pytest.mark.parametrize('coverage',['partial','missing','unknown','future','outside_period'])
def test_noncomplete_coverage_preserves_observed_evidence_without_zero_filling(coverage):
    assert count_measure(3,coverage)['value'] is None
    assert count_measure(3,coverage)['observed_count']==3
    rate=rate_measure(1,4,coverage)
    assert rate['value'] is None and rate['numerator'] is None and rate['denominator'] is None
    assert (rate['observed_numerator'],rate['observed_denominator'])==(1,4)
    assert rate['missing_reason']=='incomplete_coverage'


def test_zero_denominator_is_unavailable_but_true_zero_rate_is_zero():
    assert rate_measure(0,0,'complete')['value'] is None
    assert rate_measure(0,5,'complete')['value']==0
    assert count_measure(0,'complete')['value']==0
    for numerator,denominator in [(-1,2),(3,2)]:
        with pytest.raises(ValueError):rate_measure(numerator,denominator,'complete')


def test_statistics_and_strict_calendar_rolling_mean():
    summary=describe([None,0,2])
    assert summary['n_total']==3 and summary['n_available']==2 and summary['n_missing']==1
    assert summary['mean']==summary['median']==1
    assert summary['sample_standard_deviation']==math.sqrt(2)
    assert summary['missing_proportion']==1/3
    assert describe([1])['sample_standard_deviation'] is None
    assert describe([None,None])['mean'] is None
    assert rolling_mean([None,0,0,0,0,0,0,0])==[None]*7+[0]
    assert rolling_mean([1,2,None,4,5,6],window=3)==[None,None,None,None,None,5]
    with pytest.raises(ValueError):rolling_mean([1],0)


def test_all_retrospective_dates_reconcile_with_raw_source_and_denominators(repository,rows):
    result=reconciliation(repository,rows)
    assert result['passed'] and result['all_calendar_days_checked']==183
    before,after=result['historical_correction_examples']
    assert before['analysis']['laboratory']['COVID19']['positive_patients']['observed_count']==0
    assert after['analysis']['laboratory']['COVID19']['positive_patients']['observed_count']==1
    assert after['analysis']['laboratory']['COVID19']['positive_patients']['value'] is None


def test_missing_days_and_genuine_empty_days_have_different_meaning(rows):
    by_day={row['date']:row for row in rows}
    zero=by_day['2026-06-15'];missing=by_day['2026-07-12'];partial=by_day['2026-11-20']
    assert zero['visit_patients']['value']==0
    assert zero['symptoms']['fever']['patients']['value']==0
    assert zero['symptoms']['fever']['rate']['value'] is None
    assert zero['laboratory']['COVID19']['test_positivity']['value'] is None
    assert missing['visit_patients']['value'] is None and missing['visit_patients']['observed_count']==0
    assert missing['laboratory_coverage']=='complete'  # Independent feeds.
    assert partial['symptoms']['fever']['patients']['value'] is None
    assert partial['symptoms']['fever']['patients']['observed_count']>0


def test_test_item_and_patient_units_do_not_collapse_repeats(rows):
    assert any(row['laboratory'][target]['positive_items']['observed_count']>row['laboratory'][target]['positive_patients']['observed_count']
               for row in rows for target in ('COVID19','FLU_A','FLU_B'))
    for row in rows:
        for target in ('COVID19','FLU_A','FLU_B'):
            lab=row['laboratory'][target]
            assert lab['test_positivity']['observed_numerator']==lab['positive_items']['observed_count']
            assert lab['test_positivity']['observed_denominator']==lab['definitive_items']['observed_count']


def test_historical_cutoffs_keep_unavailable_totals_and_right_censoring(rows,historical):
    assert len(historical)==183
    for row in historical:
        early=row['snapshots_by_days_after_day_start']['1']['data']
        assert early['laboratory_coverage']=='unknown'
        assert early['laboratory']['COVID19']['positive_patients']['value'] is None
        assert row['snapshots_by_days_after_day_start']['3']['data']['laboratory_coverage']!='complete'
    assert historical[-1]['snapshots_by_days_after_day_start']['7']['right_censored'] is True
    assert historical[-1]['snapshots_by_days_after_day_start']['7']['data'] is None
    assert sum(row['snapshots_by_days_after_day_start']['7']['right_censored'] for row in historical)==1
    for latest,old in zip(rows,historical):
        sample=old['snapshots_by_days_after_day_start']['7']['data']
        if sample:
            for target in ('COVID19','FLU_A','FLU_B'):
                assert sample['laboratory'][target]['positive_patients']['observed_count']==latest['laboratory'][target]['positive_patients']['observed_count']


def test_csv_nulls_are_empty_and_weekday_statistics_keep_their_denominators(rows):
    catalog=series_catalog(rows)
    output=list(csv.DictReader(io.StringIO(csv_bytes(rows,catalog).decode())))
    key=next(row for row in output if row['date']=='2026-07-12' and row['series_id']=='symptom.fever.patients')
    assert key['value']=='' and key['coverage']=='missing' and key['observed_count']=='0'
    rate=next(row for row in output if row['date']=='2026-06-15' and row['series_id']=='symptom.fever.rate')
    assert rate['value']=='' and rate['denominator']=='0' and rate['coverage']=='complete'
    fever=catalog['symptom.fever.patients']
    assert fever['description']['n_available']==179
    assert sum(value['n_total'] for value in fever['day_of_week'].values())==183
    assert sum(fever['missing_reasons'].values())==fever['description']['n_missing']


def test_figures_are_standalone_and_gaps_start_new_segments(repository,rows,historical):
    assert path_segments([0,1,None,3],lambda i:i,lambda v:v)=='M0.000,0.000 L1.000,1.000 M3.000,3.000'
    audit=source_audit(repository,rows,historical)
    figures=daily_figures(rows,series_catalog(rows))|historical_figures(rows,historical)
    figures['delays.svg']=delay_figure(audit)
    assert len(figures)==6
    for content in figures.values():
        tree=ET.fromstring(content)
        assert tree.tag.endswith('svg')
        assert b'Synthetic data only' in content
        assert b'NaN' not in content and b'Infinity' not in content
    assert audit['reporting_delays_hours']['first_finalized_availability']['median']==20
    assert sum(audit['laboratory_coverage_days'].values())==183


@pytest.mark.parametrize('directory',['backend/data','backend/tests/fixtures','backend/research/data','backend/models','frontend'])
def test_research_output_cannot_overwrite_sources(directory):
    with pytest.raises(ValueError):validate_output(ROOT/directory)


def test_production_import_does_not_import_the_research_module():
    result=subprocess.run([sys.executable,'-c',"import sys; import main; assert not any(k.startswith('research.surveillance') for k in sys.modules)"],cwd=ROOT/'backend',capture_output=True,text=True)
    assert result.returncode==0,result.stderr
