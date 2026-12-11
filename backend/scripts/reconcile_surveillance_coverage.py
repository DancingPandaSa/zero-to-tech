"""Independent source-to-HTTP reconciliation; preserves earlier review artifacts."""
import json
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
from scripts.reconcile_surveillance import source_evidence


def main():
    cutoff = '2026-12-06T00:00:00+08:00'
    cases = []
    with TestClient(app) as client:
        queries = [(d, cutoff) for d in ('2026-06-01', '2026-06-10', '2026-06-13', '2026-06-15', '2026-06-20', '2026-07-12', '2026-11-20', '2026-11-30')]
        queries += [('2026-06-01', t) for t in ('2026-06-05T06:32:59+08:00', '2026-06-05T06:33:00+08:00')]
        for day, snapshot in queries:
            query = dict(start_date=day, end_date=day, as_of=snapshot)
            response = client.get('/api/surveillance/summary', params=query)
            response.raise_for_status()
            data = response.json()['data']['snapshot']
            metrics = {m['metric_id']: m for m in data['metrics']}
            evidence = source_evidence(day, snapshot)
            sets = evidence['patient_sets']
            for symptom in ('fever', 'cough', 'sore_throat', 'runny_nose', 'headache', 'fatigue', 'shortness_of_breath'):
                sets[symptom] = sorted({r['patient_id'] for r in evidence['qualifying_symptom_observations'] if r['symptom_id'] == symptom})
            for key, patients in sets.items():
                assert metrics[key]['observed_count'] == len(patients), (day, key)
                assert metrics[key]['count'] is None or metrics[key]['count'] == len(patients)
            cases.append(dict(query=query, source=evidence, api_snapshot=data, matched=True))
        for path in ('summary', 'trends', 'symptoms'):
            response = client.get('/api/surveillance/' + path, params=dict(start_date='2026-11-01', end_date='2026-11-30', rolling_window=7))
            response.raise_for_status()
    output = Path(__file__).resolve().parents[2] / 'docs/surveillance/phase-3-reconciliation.json'
    output.write_text(json.dumps(dict(synthetic=True, cases=cases), indent=2) + '\n')
    print(f'PASS: {len(cases)} independent source reconciliations; all three endpoints HTTP 200.')


if __name__ == '__main__':
    main()
