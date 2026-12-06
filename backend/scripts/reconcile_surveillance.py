"""Reproduce source-row reconciliations and real in-process API examples for review.

Reads JSON independently of the aggregation service and preserves patient/result evidence.
Run from backend/: python -m scripts.reconcile_surveillance --output-dir ../docs/surveillance
Uses existing FastAPI TestClient/httpx test dependencies. No database or network server.
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from main import app
from services.surveillance_validation import DEFAULT_DIRECTORY


def source_evidence(day: str, as_of: str, visit_type: str | None = None):
    """Independent source scan; does not call service aggregation or latest_results()."""
    encounters = json.loads((DEFAULT_DIRECTORY / "encounters.json").read_text())
    symptoms = json.loads((DEFAULT_DIRECTORY / "symptoms.json").read_text())
    revisions = json.loads((DEFAULT_DIRECTORY / "laboratory_results.json").read_text())
    cutoff, zone = datetime.fromisoformat(as_of), ZoneInfo("Asia/Taipei")
    visible_encounters = {row["encounter_id"]: row for row in encounters
                          if datetime.fromisoformat(row["visited_at"]) <= cutoff
                          and (not visit_type or row["visit_type"] == visit_type)}
    day_encounters = {key: row for key, row in visible_encounters.items()
                      if datetime.fromisoformat(row["visited_at"]).astimezone(zone).date().isoformat() == day}
    observations = [row for row in symptoms if row["encounter_id"] in day_encounters
                    and datetime.fromisoformat(row["observed_at"]) <= cutoff
                    and row["status"] == "present" and row["experiencer"] == "self" and row["temporality"] == "current"]
    fever = [row for row in observations if row["symptom_id"] == "fever"]
    latest = {}
    for row in revisions:
        if row["encounter_id"] in visible_encounters and datetime.fromisoformat(row["available_at"]) <= cutoff:
            if row["result_id"] not in latest or row["revision"] > latest[row["result_id"]]["revision"]:
                latest[row["result_id"]] = row
    positive = [row for row in latest.values() if row["status"] in ("final", "corrected")
                and row["value"] == "positive" and row["collected_at"]
                and datetime.fromisoformat(row["collected_at"]).astimezone(zone).date().isoformat() == day]
    history = [{key: row[key] for key in ("result_record_id", "result_id", "patient_id", "encounter_id", "pathogen_id", "revision", "status", "value", "collected_at", "resulted_at", "available_at")}
               | {"visible_at_as_of": datetime.fromisoformat(row["available_at"]) <= cutoff}
               for row in revisions if row["encounter_id"] in visible_encounters and row["collected_at"]
               and datetime.fromisoformat(row["collected_at"]).astimezone(zone).date().isoformat() == day]
    patient_sets = {"fever": sorted({row["patient_id"] for row in fever}),
                    "total_symptomatic": sorted({row["patient_id"] for row in observations})}
    for pathogen in ("COVID19", "FLU_A", "FLU_B"):
        patient_sets[pathogen] = sorted({row["patient_id"] for row in positive if row["pathogen_id"] == pathogen})
    return {"encounters": [{key: row[key] for key in ("encounter_id", "patient_id", "visited_at", "visit_type")} for row in day_encounters.values()],
            "qualifying_fever_observations": [{key: row[key] for key in ("symptom_record_id", "encounter_id", "patient_id", "observed_at")} for row in fever],
            "qualifying_symptom_observations": [{key: row[key] for key in ("symptom_record_id", "encounter_id", "patient_id", "symptom_id")} for row in observations],
            "patient_sets": patient_sets, "laboratory_revision_evidence": history}


def build_review_artifacts():
    manifest = json.loads((DEFAULT_DIRECTORY / "manifest.json").read_text())
    cases = [(day, manifest["snapshot_at"], None) for day in ("2026-06-01", "2026-06-15", "2026-07-12", "2026-08-15")]
    cases += [("2026-06-01", cutoff, "inpatient") for cutoff in
              ("2026-06-05T06:32:59+08:00", "2026-06-05T06:33:00+08:00")]
    audits, examples = [], []
    with TestClient(app) as client:
        for day, cutoff, visit_type in cases:
            params = {"start_date": day, "end_date": day, "as_of": cutoff}
            if visit_type:
                params["visit_type"] = visit_type
            response = client.get("/api/surveillance/summary", params=params, headers={"X-Request-ID": "surveillance-reconciliation"})
            response.raise_for_status()
            payload = response.json()
            metrics = {row["metric_id"]: row for row in payload["data"]["snapshot"]["metrics"]}
            evidence = source_evidence(day, cutoff, visit_type)
            for metric, patients in evidence["patient_sets"].items():
                assert metrics[metric]["observed_count"] == len(patients), (day, metric)
            audits.append({"request": params, "source_evidence": evidence,
                           "api_counts": {metric: metrics[metric] for metric in evidence["patient_sets"]},
                           "source_and_api_observed_counts_match": True})
        requests = [("summary", {"start_date": "2026-06-01", "end_date": "2026-06-02", "selected_date": "2026-06-01"}),
                    ("trends", {"start_date": "2026-06-15", "end_date": "2026-06-15", "symptom": ["fever", "cough"], "rolling_window": 7}),
                    ("symptoms", {"start_date": "2026-06-01", "end_date": "2026-06-01", "symptom": ["fever", "cough"]})]
        for endpoint, parameters in requests:
            response = client.get(f"/api/surveillance/{endpoint}", params=parameters, headers={"X-Request-ID": "surveillance-example"})
            response.raise_for_status()
            examples.append({"method": "GET", "path": f"/api/surveillance/{endpoint}", "query": parameters,
                             "status": response.status_code, "response": response.json()})
    return ({"synthetic": True, "description": "Independent source scans with patient IDs and result revisions; observed counts are checked against actual API responses. See phase-2.md for interpretation.", "cases": audits},
            {"synthetic": True, "description": "Actual TestClient request/response examples, not hand-authored response estimates.", "examples": examples})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    reconciliation, examples = build_review_artifacts()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in (("phase-2-reconciliation.json", reconciliation), ("phase-2-examples.json", examples)):
        (args.output_dir / name).write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"PASS: {len(reconciliation['cases'])} source reconciliations and {len(examples['examples'])} actual endpoint examples.")
