"""Experiments B and C (PREREGISTRATION.md) on real Hyperliquid hourly candles."""
from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path

from . import market
from .miners import herd, momentum
from .protocol import COINS
from .scoring import coin_score

LOOKBACKS = (1, 3, 6, 12, 24)
KS = (-0.10, -0.05, -0.02, 0.02, 0.05, 0.10)
VOL = 72


def load(cache_dir: Path) -> dict[str, list[dict]]:
    return {c: market.history(c, "1h", 5000, cache=cache_dir / f"{c}-1h.json") for c in COINS}


def aligned(data: dict[str, list[dict]]) -> tuple[list[int], dict[str, list[float]]]:
    common = set.intersection(*(set(r["t"] for r in rows) for rows in data.values()))
    ts = sorted(common)
    closes = {c: [r["c"] for r in sorted(rows, key=lambda r: r["t"]) if r["t"] in common]
              for c, rows in data.items()}
    return ts, closes


def round_scores(closes, idx, lookback, k):
    """Mean coin score per hour index i: forecast at close i, outcome close i+1 vs close i."""
    out = []
    for i in idx:
        s = 0.0
        for c in COINS:
            xs = closes[c]
            p = momentum(xs[i - VOL - 25: i + 1], lookback, k, VOL)
            y = 1 if xs[i + 1] > xs[i] else 0
            s += coin_score(p, y)
        out.append(s / len(COINS))
    return out


def experiment_b(cache_dir: Path, perms: int = 1000) -> dict:
    data = load(cache_dir)
    ts, closes = aligned(data)
    n = len(ts)
    usable = list(range(VOL + max(LOOKBACKS) + 1, n - 1))
    split = usable[int(len(usable) * 0.7)]
    ins = [i for i in usable if i < split]
    oos = [i for i in usable if i >= split]
    grid = []
    for L in LOOKBACKS:
        for k in KS:
            sc = round_scores(closes, ins, L, k)
            grid.append({"L": L, "k": k, "in_sample_mean": sum(sc) / len(sc)})
    best = max(grid, key=lambda g: g["in_sample_mean"])
    # out of sample, frozen rule
    probs = {c: [momentum(closes[c][i - VOL - 25: i + 1], best["L"], best["k"], VOL) for i in oos] for c in COINS}
    ys = {c: [1 if closes[c][i + 1] > closes[c][i] else 0 for i in oos] for c in COINS}

    def mean_score(pp):
        tot = 0.0
        for c in COINS:
            tot += sum(coin_score(p, y) for p, y in zip(pp[c], ys[c]))
        return tot / (len(oos) * len(COINS))

    obs = mean_score(probs)
    rng = random.Random(7)
    ge = 0
    perm_scores = []
    for _ in range(perms):
        order = list(range(len(oos)))
        rng.shuffle(order)
        pp = {c: [probs[c][j] for j in order] for c in COINS}
        s = mean_score(pp)
        perm_scores.append(s)
        ge += s >= obs
    pval = (ge + 1) / (perms + 1)
    iso = lambda t: datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")  # noqa: E731
    return {
        "hours_aligned": n, "first_hour": iso(ts[0]), "last_hour": iso(ts[-1]),
        "in_sample_hours": len(ins), "out_of_sample_hours": len(oos),
        "out_of_sample_from": iso(ts[oos[0]]), "grid": grid, "frozen": best,
        "oos_mean_score": obs, "perm_mean": sum(perm_scores) / perms, "perm_p": pval,
        "B1": {"pass": obs > 0 and pval < 0.05},
        "up_rate_oos": {c: sum(ys[c]) / len(ys[c]) for c in COINS},
    }


def experiment_c(history_json: Path, cache_dir: Path) -> dict:
    rows = json.loads(Path(history_json).read_text())
    out = {"snapshots": len(rows), "coins": {}}
    for coin in ("HYPE", "SOL"):
        hourly = {r["t"]: r["c"] for r in market.history(coin, "1h", 5000, cache=cache_dir / f"{coin}-1h.json")}
        scores = []
        for r in rows:
            v = r.get(coin) or {}
            if v.get("p") is None:
                continue
            h0 = (int(r["t"]) // 3600 + 1) * 3600  # first full hour after the snapshot
            a, b = hourly.get(h0 - 3600), hourly.get(h0)
            if a is None or b is None:
                continue
            y = 1 if b > a else 0
            scores.append(coin_score(herd(v["p"]), y))
        out["coins"][coin] = {"scored": len(scores),
                              "mean_score": (sum(scores) / len(scores)) if scores else None}
    out["label"] = "shadow/untested"
    return out
