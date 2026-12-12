"""Restore an analysis-history backup without bringing back deleted or expired data (design section 7.7).

Run from backend/ with the app's environment. Without --apply it is a dry run: the backup is copied, checked,
cleaned and counted, and the live database is not touched. With --apply the cleaned copy replaces the live
database: STOP THE APP FIRST, and back up the live database if it is still readable.

    set -a; . ./.env; set +a
    python -m scripts.restore_history_db var/backups/germ_lab-20300101T090000Z.db           # dry run
    python -m scripts.restore_history_db var/backups/germ_lab-20300101T090000Z.db --apply   # replace

--live-db-lost: the live database is gone or unreadable, so deletions made after the backup cannot be replayed.
Those records and sessions come back until they expire (the gap in section 7.7). Use only when that is accepted.
Prints file names and counts only. Exit code 1 on failure.
"""

import argparse
import sys
from pathlib import Path

from config import ConfigError, history_settings
from services.history_lifecycle import LifecycleError, restore_backup
from services.history_runtime import utc_now


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Restore an analysis-history backup (dry run unless --apply).")
    parser.add_argument("backup", type=Path, help="backup file, e.g. var/backups/germ_lab-YYYYMMDDTHHMMSSZ.db")
    parser.add_argument("--apply", action="store_true", help="replace the live database (stop the app first)")
    parser.add_argument("--live-db-lost", action="store_true",
                        help="restore although the live database's deletions cannot be replayed")
    args = parser.parse_args(argv)
    try:
        report = restore_backup(history_settings(), args.backup, utc_now(),
                                apply=args.apply, live_db_lost=args.live_db_lost)
    except (ConfigError, LifecycleError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    replay, purged = report.replay, report.purged
    print(f"backup: {args.backup.name} (integrity ok)")
    if report.replayed_live_tombstones:
        print(f"deletions replayed: tombstones_copied={replay.tombstones_copied} "
              f"records={replay.records} sessions={replay.sessions}")
    else:
        print("WARNING: live database lost; deletions made after this backup were NOT replayed")
    print(f"expired by time and purged: sessions={purged.sessions} records={purged.records} "
          f"tombstones={purged.tombstones}")
    print(f"restored database holds: sessions={report.sessions} records={report.records}")
    print("live database replaced" if report.applied else "dry run: live database not changed (use --apply)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
