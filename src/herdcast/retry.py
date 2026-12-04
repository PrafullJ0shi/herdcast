"""Small retry helper for network calls (chain RPC, drand HTTP, Hyperliquid)."""
from __future__ import annotations

import time


def retry(fn, *, attempts: int = 4, base: float = 2.0, retry_on=(Exception,), giveup=(), log=None):
    """Call ``fn()`` up to ``attempts`` times with exponential backoff (2, 4, 8 s by default).

    Exceptions in ``giveup`` are raised at once; the last error is raised after the final try.
    """
    last = None
    for i in range(attempts):
        try:
            return fn()
        except giveup:
            raise
        except retry_on as e:  # noqa: PERF203
            last = e
            if log:
                log(f"attempt {i + 1}/{attempts} failed: {type(e).__name__}: {str(e)[:160]}")
            if i < attempts - 1:
                time.sleep(base * (2 ** i))
    raise last
