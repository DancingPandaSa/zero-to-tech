"""Build or verify the isolated Symptom Watch synthetic dataset.

From backend/: python -m scripts.generate_surveillance --write
               python -m scripts.generate_surveillance --check
No network, clinical NLP, real patient data, clock-based seeds or application writes.
"""

import argparse
import hashlib
import json
import logging
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from schemas.surveillance import (
    PATHOGENS, SYMPTOMS, Encounter, LaboratoryResult, SurveillanceDataset, SymptomRecord,
)
from services.surveillance_validation import DEFAULT_DIRECTORY, load_dataset, validate_dataset

SEED = 20261206
START = date(2026, 6, 1)
END = date(2026, 11, 30)
ZONE = ZoneInfo("Asia/Taipei")
SNAPSHOT = datetime(2026, 12, 6, tzinfo=ZONE)
MISSING_DAYS = {date(2026, 7, 12), date(2026, 9, 8)}
PARTIAL_DAYS = {date(2026, 8, 15), date(2026, 11, 20)}
ZERO_DAY = date(2026, 6, 15)
logger = logging.getLogger("germ_lab.surveillance.generator")


def json_bytes(value) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode("utf-8")


def generate_dataset(seed: int = SEED) -> SurveillanceDataset:
    """Return exactly 600 patients / 900 encounters; relationships are created directly."""
    rng = random.Random(seed)
    days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
    initial_days = [day for day in days if day <= END - timedelta(days=5) and day not in MISSING_DAYS | {ZERO_DAY}]
    encounters, symptoms, labs = [], [], []
    order_serial = 0
    result_serial = 0

    def add_order(encounter, mode="random", delay_days=0):
        nonlocal order_serial, result_serial
        order_serial += 1
        order_id = f"SYN-SW-O{order_serial:04d}"
        specimen_id = f"SYN-SW-SP{order_serial:04d}"
        visit = datetime.fromisoformat(encounter["visited_at"])
        ordered = visit + timedelta(minutes=30, days=delay_days)
        collected = ordered + timedelta(minutes=15)
        result_time = collected + timedelta(hours=rng.choice([2, 12, 36, 60]))
        available = result_time + timedelta(hours=rng.choice([0, 2, 8]))
        targets = list(PATHOGENS) if mode != "random" or rng.random() < 0.75 else [rng.choice(PATHOGENS)]
        lifecycle = "pending" if mode == "pending" else (
            rng.choices(["final", "pending", "cancelled"], [85, 12, 3])[0] if mode == "random" else "final")
        method = rng.choice(["pcr", "rapid_antigen"])
        for pathogen in targets:
            result_serial += 1
            result_id = f"SYN-SW-R{result_serial:05d}"
            base = {"result_id": result_id, "encounter_id": encounter["encounter_id"],
                    "patient_id": encounter["patient_id"], "order_id": order_id,
                    "pathogen_id": pathogen, "method": method, "ordered_at": ordered.isoformat()}
            history = []

            def append(status, value, collection, resulted, available_at):
                revision = len(history) + 1
                row = {**base, "result_record_id": f"{result_id}-V{revision}",
                       "revision": revision, "supersedes_revision": revision - 1 if revision > 1 else None,
                       "specimen_id": specimen_id if collection else None,
                       "collected_at": collection.isoformat() if collection else None,
                       "resulted_at": resulted.isoformat() if resulted else None,
                       "available_at": available_at.isoformat(), "status": status, "value": value}
                history.append(row)

            if lifecycle == "pending":
                append("pending", None, None, None, ordered + timedelta(minutes=1))
            elif lifecycle == "cancelled":
                append("pending", None, None, None, ordered + timedelta(minutes=1))
                append("cancelled", None, None, None, ordered + timedelta(hours=1))
            else:
                value = ("negative" if mode in ("negative", "correction") else
                         "positive" if mode == "coinfection" else
                         rng.choices(["positive", "negative", "indeterminate"], [20, 76, 4])[0])
                if order_serial % 7 == 0:
                    append("pending", None, None, None, ordered + timedelta(minutes=1))
                append("final", value, collected, result_time, available)
                if (mode == "correction" and pathogen == "COVID19") or (mode == "random" and result_serial % 41 == 0):
                    append("corrected", "positive" if value != "positive" else "negative", collected,
                           available + timedelta(hours=20), available + timedelta(days=1))
            labs.extend(history)

    for index in range(900):
        if index < 600:
            patient = index + 1
            visit_day = START + timedelta(days=index) if index < 10 else rng.choice(initial_days)
            visit = datetime.combine(visit_day, time(rng.randrange(8, 17), rng.randrange(60)), ZONE)
        elif index < 630:
            patient = index - 599
            visit = datetime.fromisoformat(encounters[patient - 1]["visited_at"]) + timedelta(hours=4)
        else:
            patient = rng.randrange(1, 601)
            initial = datetime.fromisoformat(encounters[patient - 1]["visited_at"])
            candidates = [day for day in days if initial.date() <= day and day not in MISSING_DAYS | {ZERO_DAY}]
            visit = datetime.combine(rng.choice(candidates), time(rng.randrange(8, 20), rng.randrange(60)), ZONE)

        assessment = rng.choices(["complete", "partial", "missing"], [80, 15, 5])[0]
        states = {key: rng.choices(["present", "absent", "uncertain"], [30, 62, 8])[0] for key in SYMPTOMS}
        if assessment == "partial":
            states[rng.choice(SYMPTOMS)] = "unknown"
        temp = round(rng.uniform(36.2, 39.5), 1) if rng.random() < 0.7 else None
        ari = rng.choice(["present", "present", "absent", "unknown"])
        onset = visit.date() - timedelta(days=rng.randrange(0, 15)) if rng.random() < 0.75 else None

        # Named, stable learning fixtures: ILI met, negative, pending, untested,
        # multiple pathogens, missing assessment, ILI not met, missing onset, 10/11-day boundary.
        if index < 10 or index == 600:
            assessment = "missing" if index == 5 else "complete"
            states = {key: "present" if key in ("fever", "cough") else "absent" for key in SYMPTOMS}
            temp, ari, onset = 38.2, "present", visit.date() - timedelta(days=2)
            if index == 6:
                states["cough"] = "absent"
            if index == 7:
                onset = None
            if index in (8, 9):
                onset = visit.date() - timedelta(days=index + 2)
        if assessment == "missing":
            temp, ari, onset = None, "unknown", None

        encounter = {"encounter_id": f"SYN-SW-E{index + 1:04d}", "patient_id": f"SYN-SW-P{patient:04d}",
                     "visited_at": visit.isoformat(), "visit_type": rng.choice(["outpatient", "emergency", "inpatient"]),
                     "facility_id": "SYN-SW-HOSPITAL", "department_id": rng.choice(["medicine", "emergency", "respiratory"]),
                     "assessment_status": assessment, "measured_temp_c": temp,
                     "temperature_measured_at": (visit + timedelta(minutes=5)).isoformat() if temp is not None else None,
                     "acute_respiratory_illness": ari, "respiratory_onset_date": onset.isoformat() if onset else None}
        encounters.append(encounter)
        if assessment != "missing":
            for key in SYMPTOMS:
                state = states[key]
                who = "self" if index < 10 or index == 600 else rng.choices(["self", "family", "other"], [95, 3, 2])[0]
                when = "current" if index < 10 or index == 600 else rng.choices(["current", "past", "resolved"], [90, 5, 5])[0]
                symptom_onset = onset if state == "present" else None
                symptoms.append({"symptom_record_id": f"SYN-SW-S{len(symptoms) + 1:05d}",
                                 "encounter_id": encounter["encounter_id"], "patient_id": encounter["patient_id"],
                                 "symptom_id": key, "status": state, "experiencer": who, "temporality": when,
                                 "observed_at": (visit + timedelta(minutes=10)).isoformat(),
                                 "onset_date": symptom_onset.isoformat() if symptom_onset else None,
                                 "onset_precision": "day" if symptom_onset else "unknown",
                                 "source_type": "structured_synthetic"})
        if index == 3:
            continue
        if index in (0, 1, 2, 4):
            add_order(encounter, {0: "correction", 1: "negative", 2: "pending", 4: "coinfection"}[index])
            if index == 0:
                add_order(encounter, "negative", delay_days=1)
        elif rng.random() < 0.72:
            add_order(encounter)
            if index % 23 == 0:
                add_order(encounter, delay_days=1)

    payloads = {"encounters.json": encounters, "symptoms.json": symptoms, "laboratory_results.json": labs}
    # Hash the exact schema-normalized representation that is written to disk.
    for name, model in (("encounters.json", Encounter), ("symptoms.json", SymptomRecord),
                        ("laboratory_results.json", LaboratoryResult)):
        payloads[name] = [model.model_validate(row).model_dump(mode="json") for row in payloads[name]]
    manifest = {
        "dataset_id": "germ-lab-symptom-watch-synthetic-v1", "schema_version": "1.0",
        "metric_version": "surveillance-demo-v1", "synthetic": True, "seed": seed,
        "reporting_timezone": "Asia/Taipei", "period_start": START.isoformat(), "period_end": END.isoformat(),
        "snapshot_at": SNAPSHOT.isoformat(), "patient_count": 600, "encounter_count": 900,
        "generator": "scripts.generate_surveillance",
        "population_note": "Separate fictional population. No linkage to Virus Tracker, real patients, or Germ Detective requests.",
        "symptom_ids": list(SYMPTOMS), "pathogen_ids": list(PATHOGENS),
        "coverage": [{"date": day.isoformat(), "status": "missing" if day in MISSING_DAYS else "partial" if day in PARTIAL_DAYS else "complete",
                      "note": "Simulated feed outage; count is unknown." if day in MISSING_DAYS else
                              "Simulated incomplete feed; observed counts are partial." if day in PARTIAL_DAYS else
                              "Complete synthetic feed (zero encounters is valid)."} for day in days],
        "files": {name: {"rows": len(rows), "sha256": hashlib.sha256(json_bytes(rows)).hexdigest()} for name, rows in payloads.items()},
        "ili_definition": "WHO-based prototype: acute respiratory illness present, measured temperature >=38 C, current self cough present, and 0 <= visit_date - respiratory_onset_date <= 10 calendar days. Met / not_met / insufficient_information. Not confirmed influenza.",
        "future_follow_up": "Deferred Phase 4. Proposed experimental window: index visit <= collection < index visit + 7 days; results must be available by as_of. Not a clinical standard. No conversion metrics in Phase 1."
    }
    return SurveillanceDataset.model_validate({"manifest": manifest, "encounters": encounters,
                                               "symptoms": symptoms, "laboratory_results": labs})


def dataset_files(dataset: SurveillanceDataset) -> dict[str, bytes]:
    payload = dataset.model_dump(mode="json")
    return {"manifest.json": json_bytes(payload["manifest"]), "encounters.json": json_bytes(payload["encounters"]),
            "symptoms.json": json_bytes(payload["symptoms"]), "laboratory_results.json": json_bytes(payload["laboratory_results"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true", help="Write the generated source files and quality report.")
    action.add_argument("--check", action="store_true", help="Read-only validation and exact regeneration comparison.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DIRECTORY)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    logger.info("stage=generate status=start dataset=surveillance-v1 seed=%s", args.seed)
    expected = generate_dataset(args.seed)
    dataset = load_dataset(args.output_dir) if args.check else expected
    report = validate_dataset(dataset)
    if not report["passed"]:
        raise ValueError(f"stage=validate dataset=surveillance-v1 errors={report['errors']}")
    files = {**dataset_files(expected), "quality_report.json": json_bytes(validate_dataset(expected))}
    if args.check:
        for name, content in files.items():
            if (args.output_dir / name).read_bytes() != content:
                raise ValueError(f"stage=compare generated content mismatch: {name}")
    else:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (args.output_dir / name).write_bytes(content)
        load_dataset(args.output_dir)  # verify persisted checksums and schema, too
    logger.info("stage=validate status=complete dataset=surveillance-v1 patients=%s encounters=%s errors=0",
                report["profile"]["patients"], report["profile"]["encounters"])
    print(json_bytes(report).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
