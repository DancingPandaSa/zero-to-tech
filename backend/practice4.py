"""Learning example: join existing synthetic files and count unique fever patients.

From backend/: ../.venv/bin/python practice4.py --date 2026-06-01
No API calls, writes, predictions or extractor use. Other practice files are untouched.
"""

import argparse
import json
from datetime import date
from zoneinfo import ZoneInfo

from services.surveillance_validation import current_self_symptom, load_dataset


def fever_example(selected_date: date, visit_type: str | None = None) -> dict:
    dataset = load_dataset()
    zone = ZoneInfo(dataset.manifest.reporting_timezone)
    if not dataset.manifest.period_start <= selected_date <= dataset.manifest.period_end:
        raise ValueError("Select a date inside the dataset visit coverage.")
    # Dictionary lookup is an explicit foreign-key join, not a guessed date match.
    encounters = {row.encounter_id: row for row in dataset.encounters}
    patient_ids, encounter_ids = set(), set()
    for symptom in dataset.symptoms:
        encounter = encounters[symptom.encounter_id]
        visit_date = encounter.visited_at.astimezone(zone).date()
        if visit_date != selected_date or (visit_type and encounter.visit_type != visit_type):
            continue
        if symptom.symptom_id == "fever" and current_self_symptom(symptom):
            patient_ids.add(symptom.patient_id)  # Repeated visits do not add another patient.
            encounter_ids.add(encounter.encounter_id)
    coverage = next(row.status for row in dataset.manifest.coverage if row.date == selected_date)
    return {"synthetic": True, "date": selected_date.isoformat(), "date_basis": "visit",
            "timezone": dataset.manifest.reporting_timezone, "coverage": coverage,
            "count": len(patient_ids) if coverage == "complete" else None,
            "observed_count": len(patient_ids), "patient_ids": sorted(patient_ids),
            "encounter_ids": sorted(encounter_ids)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=date.fromisoformat, default=date(2026, 6, 1))
    parser.add_argument("--visit-type", choices=["outpatient", "emergency", "inpatient"])
    arguments = parser.parse_args()
    print(json.dumps(fever_example(arguments.date, arguments.visit_type), indent=2))
