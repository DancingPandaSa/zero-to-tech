"""Generate/check supplemental audit events only. Never writes Phase 1 source records."""

import argparse
import hashlib
from collections import Counter
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from schemas.surveillance import LaboratoryCoverageSupplement
from scripts.generate_surveillance import json_bytes
from services.surveillance_coverage import DEFAULT_COVERAGE_DIRECTORY, load_coverage, validate_coverage
from services.surveillance_validation import load_dataset


def generate_coverage(dataset):
    source = dataset.manifest
    zone = ZoneInfo(source.reporting_timezone)
    events = []
    for ordinal, day in enumerate(row.date for row in source.coverage):
        start = datetime.combine(day, time(), zone)
        # Calendar schedule is independent of laboratory record presence and symptom coverage.
        final = "missing" if ordinal % 41 == 19 else "unknown" if ordinal % 31 == 12 else "partial" if ordinal % 23 == 9 else "complete"
        events.append({"collection_date": day.isoformat(), "status": "unknown", "available_at": start.isoformat(),
                       "reason": "Simulated audit opened; no receipt/completeness assertion yet."})
        if final != "unknown":
            status = "missing" if final == "missing" else "partial"
            events.append({"collection_date": day.isoformat(), "status": status,
                           "available_at": (start + timedelta(days=1, hours=6)).isoformat(),
                           "reason": "Simulated scheduled export missing; isolated result messages may still be observed." if status == "missing" else
                                     "Simulated initial batch received; reconciliation is incomplete."})
        if final == "complete":
            events.append({"collection_date": day.isoformat(), "status": "complete",
                           "available_at": (start + timedelta(days=5)).isoformat(),
                           "reason": "Simulated independent day-five reconciliation confirms all finalized collected-result items for this date. Untested patients and uncollected orders are not negative specimens."})
    manifest = {"coverage_version": "laboratory-feed-v1", "synthetic": True,
                "source_dataset_id": source.dataset_id, "reporting_timezone": source.reporting_timezone,
                "period_start": source.period_start.isoformat(), "period_end": source.period_end.isoformat(),
                "snapshot_at": source.snapshot_at.isoformat(),
                "source_files": {name: digest.model_dump() for name, digest in source.files.items()},
                "event_file": "laboratory_feed.json", "event_count": len(events),
                "event_sha256": hashlib.sha256(json_bytes(events)).hexdigest(),
                "process": "Independent deterministic simulated audit: day ordinal from coverage start. Missing when ordinal%41==19; else unknown when ordinal%31==12; else partial when ordinal%23==9; otherwise complete. Open unknown at day start; initial partial/missing receipt at day+1 06:00; eligible dates reconcile complete at day+5 00:00. Never derive status from lab row counts. Complete means finalized collected-result feed reconciled in this synthetic snapshot, not all patients tested or no illness. Phase 1 rows, revisions and reporting delays unchanged."}
    return validate_coverage(LaboratoryCoverageSupplement.model_validate({"manifest": manifest, "events": events}), dataset)


def supplement_files(supplement):
    return {"manifest.json": json_bytes(supplement.manifest.model_dump(mode="json")),
            "laboratory_feed.json": json_bytes([row.model_dump(mode="json") for row in supplement.events])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--write", action="store_true")
    actions.add_argument("--check", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_COVERAGE_DIRECTORY)
    arguments = parser.parse_args()
    dataset = load_dataset()
    supplement = generate_coverage(dataset)
    files = supplement_files(supplement)
    if arguments.write:
        arguments.output_dir.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (arguments.output_dir / name).write_bytes(content)
    else:
        for name, content in files.items():
            if (arguments.output_dir / name).read_bytes() != content:
                raise ValueError(f"Coverage regeneration mismatch: {name}")
    load_coverage(dataset, arguments.output_dir)
    latest = {event.collection_date: event.status for event in supplement.events}
    print("PASS: deterministic supplemental coverage; final states:", dict(sorted(Counter(latest.values()).items())))
