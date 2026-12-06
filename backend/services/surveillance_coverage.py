"""Separate simulated lab-feed audit metadata, resolved strictly at historical as_of.

Completeness is an explicit synthetic receipt/reconciliation assertion, never a deduction
from lab row presence. The original Phase 1 files and availability times are untouched.
"""

import hashlib
import json
from collections import defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from schemas.surveillance import LaboratoryCoverageSupplement
from services.surveillance_validation import latest_results

DEFAULT_COVERAGE_DIRECTORY = Path(__file__).resolve().parents[1] / "data" / "surveillance_coverage" / "v1"


def validate_coverage(supplement, dataset):
    manifest, source = supplement.manifest, dataset.manifest
    if (manifest.source_dataset_id, manifest.reporting_timezone, manifest.period_start,
        manifest.period_end, manifest.snapshot_at, manifest.source_files) != (
            source.dataset_id, source.reporting_timezone, source.period_start,
            source.period_end, source.snapshot_at, source.files):
        raise ValueError("Coverage supplement is not bound to this exact source dataset.")
    if len(supplement.events) != manifest.event_count:
        raise ValueError("Coverage event count mismatch.")
    zone = ZoneInfo(manifest.reporting_timezone)
    by_day = defaultdict(list)
    seen = set()
    for event in supplement.events:
        key = (event.collection_date, event.available_at)
        if key in seen:
            raise ValueError("Duplicate lab coverage date/availability event.")
        seen.add(key)
        if not source.period_start <= event.collection_date <= source.period_end:
            raise ValueError("Coverage date is outside the source period.")
        start = datetime.combine(event.collection_date, time(), zone)
        if not start <= event.available_at <= source.snapshot_at:
            raise ValueError("Coverage availability is outside its day/snapshot.")
        if event.status == "complete" and event.available_at < start + timedelta(days=5):
            raise ValueError("Complete coverage precedes the simulated five-day reconciliation.")
        by_day[event.collection_date].append(event)
    if set(by_day) != {row.date for row in source.coverage}:
        raise ValueError("Lab audit must independently cover every collection date.")
    revisions_by_day = defaultdict(list)
    for row in dataset.laboratory_results:
        if row.collected_at:
            revisions_by_day[row.collected_at.astimezone(zone).date()].append(row)
    for day, events in by_day.items():
        events.sort(key=lambda row: row.available_at)
        if events[0].status != "unknown":
            raise ValueError("Every day must begin with an explicit unknown audit state.")
        for event in events:
            if event.status != "complete":
                continue
            # A simulated complete assertion is invalid if known source history contradicts it.
            if any(row.available_at > event.available_at for row in revisions_by_day[day]):
                raise ValueError("Complete assertion precedes a result revision for that collection date.")
            if any(row.status == "pending" and row.collected_at and row.collected_at.astimezone(zone).date() == day
                   for row in latest_results(dataset, event.available_at)):
                raise ValueError("Complete assertion has an unresolved collected pending result.")
    return supplement


def load_coverage(dataset, directory: Path = DEFAULT_COVERAGE_DIRECTORY):
    path = directory / "manifest.json"
    if not path.exists():
        # Missing supplemental metadata is unknown, never inferred complete.
        return None
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("event_file") != "laboratory_feed.json":
        raise ValueError("Unexpected lab coverage event filename.")
    content = (directory / "laboratory_feed.json").read_bytes()
    if hashlib.sha256(content).hexdigest() != manifest["event_sha256"]:
        raise ValueError("Lab coverage checksum mismatch.")
    supplement = LaboratoryCoverageSupplement.model_validate({"manifest": manifest, "events": json.loads(content)})
    return validate_coverage(supplement, dataset)


def coverage_as_of(events, day, as_of):
    visible = [event for event in events.get(day, ()) if event.available_at <= as_of]
    return max(visible, key=lambda event: event.available_at) if visible else None
