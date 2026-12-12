"""Phase 2: the in-memory sliding-window rate limiter. Keys are synthetic documentation addresses (RFC 5737)."""

from datetime import timedelta

import pytest

from services.rate_limit import SlidingWindowLimiter
from tests.history_support import T0

MINUTE = timedelta(minutes=1)
IP_A, IP_B = "192.0.2.1", "192.0.2.2"      # reserved for documentation, never real users


def test_allows_up_to_the_limit_then_refuses_with_retry_after():
    limiter = SlidingWindowLimiter(limit=3)
    assert [limiter.allow(IP_A, T0 + n * MINUTE)[0] for n in range(3)] == [True, True, True]
    allowed, retry_after = limiter.allow(IP_A, T0 + 10 * MINUTE)
    assert allowed is False
    assert retry_after == 50 * 60              # the first hit (T0) leaves the window at T0 + 60 min


def test_the_window_slides():
    limiter = SlidingWindowLimiter(limit=2)
    limiter.allow(IP_A, T0)
    limiter.allow(IP_A, T0 + 30 * MINUTE)
    assert limiter.allow(IP_A, T0 + 59 * MINUTE)[0] is False
    assert limiter.allow(IP_A, T0 + 60 * MINUTE)[0] is True   # the T0 hit has left the window


def test_refused_requests_do_not_extend_the_block():
    limiter = SlidingWindowLimiter(limit=1)
    limiter.allow(IP_A, T0)
    for n in range(1, 50):
        limiter.allow(IP_A, T0 + n * MINUTE)   # hammering while blocked
    assert limiter.allow(IP_A, T0 + 60 * MINUTE)[0] is True


def test_keys_are_independent():
    limiter = SlidingWindowLimiter(limit=1)
    assert limiter.allow(IP_A, T0)[0] is True
    assert limiter.allow(IP_B, T0)[0] is True
    assert limiter.allow(IP_A, T0)[0] is False


def test_memory_is_bounded_by_dropping_the_longest_idle_key():
    limiter = SlidingWindowLimiter(limit=1, max_keys=2)
    limiter.allow("192.0.2.10", T0)
    limiter.allow("192.0.2.11", T0)
    limiter.allow("192.0.2.12", T0)
    assert limiter.tracked_keys() == 2
    assert limiter.allow("192.0.2.10", T0)[0] is True          # it was forgotten, so it starts again


@pytest.mark.parametrize("arguments", [{"limit": 0}, {"limit": 1, "max_keys": 0},
                                       {"limit": 1, "window": timedelta(0)}])
def test_invalid_configuration_is_rejected(arguments):
    with pytest.raises(ValueError):
        SlidingWindowLimiter(**arguments)


# ----- Phase 3: concurrent requests and tracked-address capacity -----

def _hammer(limiter, keys, now):
    """Call allow() from many threads at once; return the allowed flags in completion order."""
    import threading
    results, lock, start = [], threading.Lock(), threading.Barrier(len(keys))

    def run(key):
        start.wait()                       # release every thread together
        allowed = limiter.allow(key, now)[0]
        with lock:
            results.append(allowed)
    threads = [threading.Thread(target=run, args=(key,)) for key in keys]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


def test_concurrent_requests_from_one_address_never_exceed_the_limit():
    limiter = SlidingWindowLimiter(limit=5)
    results = _hammer(limiter, [IP_A] * 50, T0)
    assert results.count(True) == 5 and results.count(False) == 45


def test_capacity_pressure_keeps_the_table_bounded_and_the_limit_working():
    limiter = SlidingWindowLimiter(limit=1, max_keys=20)
    limiter.allow(IP_A, T0)
    flood = [f"198.51.100.{n}" for n in range(200)]                # documentation range
    assert all(_hammer(limiter, flood, T0 + MINUTE))               # each new address gets its first request
    assert limiter.tracked_keys() == 20                             # never more than max_keys
    assert limiter.allow(IP_B, T0 + MINUTE)[0] is True              # a fresh address after the flood...
    assert limiter.allow(IP_B, T0 + MINUTE)[0] is False             # ...is still limited
    assert limiter.tracked_keys() == 20
