"""Back up the analysis-history database, then remove backups older than BACKUP_RETENTION_DAYS (design 7.7).

Run from backend/, with the same environment as the app (it reads GERM_LAB_DB_PATH, GERM_LAB_BACKUP_DIR and
BACKUP_RETENTION_DAYS), for example:
    set -a; . ./.env; set +a; python -m scripts.backup_history_db
Safe while the app runs (SQLite online backup). Prints file names and counts only. Exit code 1 on failure.
"""

import sys

from config import ConfigError, history_settings
from services.history_lifecycle import LifecycleError, create_backup
from services.history_runtime import utc_now


def main(argv: list[str] | None = None) -> int:
    try:
        result = create_backup(history_settings(), utc_now())
    except (ConfigError, LifecycleError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"backup created: {result.name}")
    print(f"old backups removed: {len(result.pruned)}" + (f" ({', '.join(result.pruned)})" if result.pruned else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
