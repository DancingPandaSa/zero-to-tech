"""Delete expired analysis-history data once and remove old backups, for a host scheduler such as cron (design 7.7).

The app already does this at start-up and every PURGE_INTERVAL_MINUTES; this covers an idle or sleeping app.
Run from backend/ with the app's environment:
    set -a; . ./.env; set +a; python -m scripts.purge_history
Prints counts only. Exit code 1 on failure.
"""

import sys

from config import ConfigError, history_settings
from services.history_lifecycle import LifecycleError, purge
from services.history_runtime import utc_now


def main(argv: list[str] | None = None) -> int:
    try:
        result = purge(history_settings(), utc_now())
    except (ConfigError, LifecycleError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    counts = result.counts
    print(f"purged: sessions={counts.sessions} records={counts.records} tombstones={counts.tombstones} "
          f"old_backups={len(result.pruned)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
