"""Ground truth from the public Hyperliquid info API (no key, read-only)."""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

from .protocol import COINS

INFO_URL = "https://api.hyperliquid.xyz/info"
INTERVAL_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600}


def candles(coin: str, interval: str, start_ms: int, end_ms: int, retries: int = 3) -> list[dict]:
    body = json.dumps({"type": "candleSnapshot", "req": {
        "coin": coin, "interval": interval, "startTime": int(start_ms), "endTime": int(end_ms)}}).encode()
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(INFO_URL, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                rows = json.load(r)
            return [{"t": int(c["t"]) // 1000, "o": float(c["o"]), "c": float(c["c"])} for c in rows]
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Hyperliquid candles failed for {coin}: {last}")


def history(coin: str, interval: str = "1h", n: int = 5000, cache: Path | None = None) -> list[dict]:
    """Most recent ``n`` closed candles, oldest first."""
    if cache and cache.exists():
        return json.loads(cache.read_text())
    step = INTERVAL_SECONDS[interval]
    now = int(time.time()) // step * step
    rows = candles(coin, interval, (now - n * step) * 1000, (now - 1) * 1000)
    rows = [r for r in rows if r["t"] + step <= now][-n:]
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(rows))
    return rows


def outcome(coin: str, cutoff: int, horizon: int, interval: str) -> int | None:
    """1 if the close at cutoff + horizon is above the close at cutoff, 0 if not.

    The close at time X is the close of the candle that ends at X. Returns None when the
    candles are not closed yet or are missing.
    """
    step = INTERVAL_SECONDS[interval]
    if horizon % step or cutoff % step:
        raise ValueError("cutoff and horizon must be multiples of the candle interval")
    if time.time() < cutoff + horizon + 2:
        return None
    rows = candles(coin, interval, (cutoff - step) * 1000, (cutoff + horizon) * 1000 - 1)
    by_t = {r["t"]: r for r in rows}
    a, b = by_t.get(cutoff - step), by_t.get(cutoff + horizon - step)
    if not a or not b:
        return None
    return 1 if b["c"] > a["c"] else 0


def outcomes(cutoff: int, horizon: int, interval: str) -> list[int | None]:
    return [outcome(c, cutoff, horizon, interval) for c in COINS]


def last_closes(coin: str, interval: str, before: int, n: int) -> list[float]:
    step = INTERVAL_SECONDS[interval]
    rows = candles(coin, interval, (before - n * step) * 1000, before * 1000 - 1)
    return [r["c"] for r in rows if r["t"] + step <= before]
