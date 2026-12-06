"""Reproducible offline EDA: python -m research.surveillance [--check] [--output-dir DIR]."""
import argparse
import csv
import hashlib
import io
import json
import logging
from pathlib import Path
import sys

from repositories.surveillance_repository import SurveillanceRepository
from .analysis import historical_views, research_days, series_catalog
from .audit import reconciliation, source_audit
from .charts import daily_figures, historical_figures, delay_figure
from .report import gallery, markdown

ROOT=Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT=ROOT/'docs/surveillance/phase-5.1'
logger=logging.getLogger('research.surveillance')


def json_bytes(value):
    return (json.dumps(value,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()


def csv_bytes(rows,catalog):
    output=io.StringIO(newline='')
    measures=['value','numerator','denominator','observed_count','observed_numerator','observed_denominator','coverage','missing_reason']
    fields=['synthetic','date','weekday','series_id','unit',*measures,'rolling_average_7d']
    writer=csv.DictWriter(output,fieldnames=fields,lineterminator='\n');writer.writeheader()
    for index,row in enumerate(rows):
        for key,entry in catalog.items():
            leaf=row
            for segment in entry['path']:leaf=leaf[segment]
            record={'synthetic':True,'date':row['date'],'weekday':row['weekday'],'series_id':key,'unit':entry['unit'],
                **{name:leaf.get(name) for name in measures},'rolling_average_7d':entry['rolling_average_7d'][index]}
            record['coverage']=leaf.get('coverage') or (row['symptom_coverage'] if entry['path'][0]=='symptoms' else row['laboratory_coverage'])
            writer.writerow(record)
    return output.getvalue().encode()


def build_artifacts(repository=None):
    repository=repository or SurveillanceRepository.load()
    source=repository.dataset.manifest
    rows=research_days(repository,source.period_start,source.period_end,source.snapshot_at)
    catalog=series_catalog(rows)
    historical=historical_views(repository)
    audit=source_audit(repository,rows,historical)
    reconciled=reconciliation(repository,rows)
    figures=daily_figures(rows,catalog)|historical_figures(rows,historical)
    figures['reporting-delays.svg']=delay_figure(audit)
    files={'daily-series.json':json_bytes({'synthetic':True,'snapshot_at':source.snapshot_at.isoformat(),
                'reporting_timezone':source.reporting_timezone,'null_semantics':'Unavailable complete values; observed evidence is retained separately. Zero denominator rates are null.', 'days':rows}),
           'daily-series.csv':csv_bytes(rows,catalog),'descriptive-statistics.json':json_bytes({'synthetic':True,'series':catalog}),
           'historical-vintages.json':json_bytes({'synthetic':True,'cutoff_rule':'Day start + 1, 3 or 7 calendar days at 00:00 inclusive, fixed source timezone; beyond-snapshot cutoffs unavailable.','days':historical}),
           'audit.json':json_bytes(audit),'reconciliation.json':json_bytes(reconciled),'report.md':markdown(audit,catalog,rows),
           **figures,'charts.html':gallery(list(figures))}
    inputs={}
    paths=list((ROOT/'backend/data/surveillance').glob('*.json'))+list((ROOT/'backend/data/surveillance_coverage/v1').glob('*.json'))
    paths += list(Path(__file__).parent.glob('*.py'))
    paths += [ROOT/'backend/services'/name for name in ('surveillance_service.py','surveillance_validation.py','surveillance_coverage.py')]
    for path in sorted(paths):inputs[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    manifest={'synthetic':True,'research_version':'exploratory-surveillance-v1','python_version':sys.version.split()[0],
              'source_dataset_id':source.dataset_id,'source_snapshot_at':source.snapshot_at.isoformat(),
              'input_sha256':inputs,'output_sha256':{name:hashlib.sha256(content).hexdigest() for name,content in files.items()},
              'claim_boundary':'Descriptive synthetic methods exercise; no predictive capability established.'}
    files['manifest.json']=json_bytes(manifest)
    return files


def validate_output(directory):
    resolved=directory.resolve()
    for name in ('backend/data','backend/services','backend/routers','backend/schemas','backend/repositories',
                 'backend/research/data','backend/research/extractor_versions','backend/models','backend/tests','frontend'):
        if resolved.is_relative_to(ROOT/name):raise ValueError('Research output cannot overwrite a protected source directory.')
    return resolved


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument('--check',action='store_true',help='Regenerate in memory and compare all declared artifacts; write nothing.')
    args=parser.parse_args()
    output=validate_output(args.output_dir)
    logging.basicConfig(level=logging.WARNING,format='%(levelname)s %(name)s %(message)s')
    logger.setLevel(logging.INFO)
    logger.info('stage=exploratory_surveillance status=start synthetic=true')
    try:
        files=build_artifacts()
        if args.check:
            for name,content in files.items():
                if (output/name).read_bytes()!=content:raise ValueError(f'Research reproducibility mismatch: {name}')
        else:
            output.mkdir(parents=True,exist_ok=True)
            for name,content in files.items():(output/name).write_bytes(content)
        logger.info('stage=exploratory_surveillance status=complete artifacts=%s mode=%s',len(files),'check' if args.check else 'write')
        print(f'PASS: {len(files)} deterministic research artifacts; synthetic only, no predictive claims.')
    except Exception:
        logger.exception('stage=exploratory_surveillance status=failed')
        raise


if __name__=='__main__':main()
