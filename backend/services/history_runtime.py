"""Start-up, status and scheduled purge for analysis history (design sections 7.7 and 7.9).

Input : environment variables through config.history_settings().
Process: when HISTORY_ENABLED=true, validate settings, resolve the CSRF secret, create and migrate the database,
         run a first purge, and build the process-wide rate limiters. ANY failure here makes history
         "unavailable" and is logged by stage and exception type only; the rest of Germ Lab starts normally.
Output : a HistoryRuntime held on app.state.history. Requests open their own connection from it.

When history is disabled, no database file is opened or created.
"""

import asyncio
import logging
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from config import ConfigError, HistorySettings, history_enabled, history_settings
from repositories.history_db import HistoryDatabaseError, connect, open_database
from services.history_lifecycle import LifecycleError, purge
from services.rate_limit import SlidingWindowLimiter
from services.session_service import SecretKeyMissing, resolve_secret

logger = logging.getLogger("germ_lab.history.runtime")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class HistoryRuntime:
    status: str                                    # "enabled" | "disabled" | "unavailable"
    settings: HistorySettings | None = None
    secret: bytes | None = field(default=None, repr=False)
    save_limiter: SlidingWindowLimiter | None = None
    session_limiter: SlidingWindowLimiter | None = None
    clock: Callable[[], datetime] = utc_now        # replaced in tests to move time forward

    @property
    def enabled(self) -> bool:
        return self.status == "enabled"

    def connect(self) -> sqlite3.Connection:
        return connect(self.settings.db_path, must_exist=True)

    def purge_once(self) -> None:
        """Delete expired data from the live database and remove old backups (design section 7.7).
        Logs counts only; never raises (the loop keeps going)."""
        try:
            result = purge(self.settings, self.clock())
            counts = result.counts
            logger.info("stage=history_purge status=ok sessions=%d records=%d tombstones=%d backups_removed=%d",
                        counts.sessions, counts.records, counts.tombstones, len(result.pruned))
        except (LifecycleError, sqlite3.Error, HistoryDatabaseError, OSError) as error:
            logger.error("stage=history_purge status=failed error=%s", type(error).__name__)


def start_history(env: Mapping[str, str] | None = None) -> HistoryRuntime:
    """Start history from the environment (os.environ by default). Never raises: failures become "unavailable"."""
    try:
        # The switch first: when history is off, no other history setting is read, so none can break it.
        if not history_enabled(env):
            logger.info("stage=history_init status=disabled")
            return HistoryRuntime("disabled")
        settings = history_settings(env)
    except ConfigError as error:
        # The message names the variable and rule, never the value (config.ConfigError).
        logger.error("stage=history_init status=failed error=ConfigError detail=%s", error)
        return HistoryRuntime("unavailable")
    try:
        secret = resolve_secret(settings)
        open_database(settings.db_path).close()     # create, set WAL, migrate; requests reconnect per request
    except (SecretKeyMissing, HistoryDatabaseError, sqlite3.Error, OSError) as error:
        logger.error("stage=history_init status=failed error=%s", type(error).__name__)
        return HistoryRuntime("unavailable", settings)
    runtime = HistoryRuntime(
        "enabled", settings, secret,
        save_limiter=SlidingWindowLimiter(settings.saves_per_hour, timedelta(hours=1), settings.rate_limit_max_keys),
        session_limiter=SlidingWindowLimiter(settings.new_sessions_per_hour, timedelta(hours=1),
                                             settings.rate_limit_max_keys),
    )
    runtime.purge_once()                            # start-up purge
    logger.info("stage=history_init status=enabled")
    return runtime


async def purge_periodically(runtime: HistoryRuntime) -> None:
    """Hourly (PURGE_INTERVAL_MINUTES) purge in a worker thread, independent of incoming requests."""
    interval = runtime.settings.purge_interval_minutes * 60
    while True:
        await asyncio.sleep(interval)
        await asyncio.to_thread(runtime.purge_once)
