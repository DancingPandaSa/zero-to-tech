"""In-memory sliding-window rate limiting for history saves and new sessions (design section 7.11).

Input : a key (in Phase 3, the client IP address) and the current time.
Process: keep the times of recent allowed requests per key; refuse once `limit` fall inside `window`.
Output : (allowed, retry_after_seconds).

Keys live only in this process's memory: never written to the database and never logged. Memory is bounded
by max_keys; when full, the key idle longest is dropped. One instance only, like SQLite (section 8.4).
"""

import math
import threading
from collections import OrderedDict, deque
from datetime import datetime, timedelta


class SlidingWindowLimiter:
    def __init__(self, limit: int, window: timedelta = timedelta(hours=1), max_keys: int = 10_000):
        if limit < 1 or max_keys < 1 or window <= timedelta(0):
            raise ValueError("limit, window and max_keys must be positive")
        self._limit = limit
        self._window = window
        self._max_keys = max_keys
        self._hits: OrderedDict[str, deque[datetime]] = OrderedDict()
        self._lock = threading.Lock()     # FastAPI runs plain endpoints in a thread pool

    def allow(self, key: str, now: datetime) -> tuple[bool, int]:
        with self._lock:
            hits = self._hits.get(key)
            if hits is None:
                hits = deque()
                self._hits[key] = hits
                while len(self._hits) > self._max_keys:
                    self._hits.popitem(last=False)
            self._hits.move_to_end(key)
            start = now - self._window
            while hits and hits[0] <= start:
                hits.popleft()
            if len(hits) >= self._limit:
                retry_after = math.ceil((hits[0] + self._window - now).total_seconds())
                return False, max(retry_after, 1)
            hits.append(now)
            return True, 0

    def tracked_keys(self) -> int:
        with self._lock:
            return len(self._hits)
