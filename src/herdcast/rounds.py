"""One round, end to end: miners seal and commit, the validator opens, scores and sets weights.

Failure handling, in order of what can go wrong:
- chain RPC errors: every commit, read and set_weights is retried with backoff;
- drand unreachable at the cutoff: opening is retried; if the beacon is still unreachable the
  round is skipped (status ``skipped: drand``) and nobody's score moves, rather than scoring
  every miner as silent;
- Hyperliquid candles missing: coins without an outcome are left out of the round score; if
  no coin has an outcome the round is skipped (status ``skipped: no outcomes``).
Every round, scored or skipped, is appended to a JSON Lines log (docs/ROUND-LOG.md).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import market
from .protocol import COINS, Forecast, PayloadError, open_sealed, reveal_time_of, seal
from .retry import retry
from .scoring import Ledger, live_ledger, score_round

IST = timezone(timedelta(hours=5, minutes=30))
LOG_VERSION = 1


class DrandUnavailable(RuntimeError):
    """The drand beacon could not be reached to open sealed forecasts."""


@dataclass
class RoundReport:
    round_id: int
    horizon: int
    cutoff_block: int
    outcomes: list
    status: str = "scored"
    accepted: dict = field(default_factory=dict)   # hotkey -> probs
    rejected: dict = field(default_factory=dict)   # hotkey -> reason
    scores: dict = field(default_factory=dict)
    skill: dict = field(default_factory=dict)
    weights: dict = field(default_factory=dict)

    def to_json(self) -> dict:
        return self.__dict__


def next_cutoff(horizon: int, now: float | None = None, min_lead: int = 30) -> int:
    now = time.time() if now is None else now
    t = (int(now) // horizon + 1) * horizon
    return t if t - now >= min_lead else t + horizon


def miner_submit(chain, hotkey: str, cutoff: int, probs) -> dict:
    """Seal a forecast to reveal at ``cutoff`` and publish it as a commitment."""
    if time.time() >= cutoff:
        raise RuntimeError("too late for this round")
    ct, drand_round = seal(Forecast(cutoff, tuple(probs)), cutoff)
    res = retry(lambda: chain.commit(hotkey, ct), attempts=3, giveup=(PermissionError, ValueError))
    if hasattr(res, "success") and not res.success:
        raise RuntimeError(f"commit failed: {getattr(res, 'message', res)}")
    return {"hotkey": hotkey, "round": cutoff, "drand_round": drand_round, "bytes": len(ct) // 2,
            "probs": [round(p, 4) for p in probs], "result": res if isinstance(res, int) else str(res)}


def snapshot_cutoff(chain, cutoff: int) -> int:
    """Validator: wait for the cutoff, then record the chain head. Later blocks do not count."""
    while time.time() < cutoff:
        time.sleep(min(1.0, cutoff - time.time()))
    return int(retry(chain.head, attempts=5))


def _open(ct: str, attempts: int = 4):
    from bittensor import timelock
    last = None
    for i in range(attempts):
        try:
            return open_sealed(ct, wait=True, timeout=30)
        except PayloadError:
            raise
        except timelock.TimelockNotReady as e:  # beacon reachable, round not out yet
            last = e
        except Exception as e:  # noqa: BLE001 - HTTP/DNS failures reaching drand
            last = e
        time.sleep(2 * (2 ** i))
    raise DrandUnavailable(f"{type(last).__name__}: {str(last)[:160]}")


def collect(chain, cutoff: int, cutoff_block: int, opener=None) -> tuple[dict, dict]:
    """Open every on-time commitment. Raises DrandUnavailable if the beacon is unreachable."""
    opener = opener or _open
    accepted, rejected = {}, {}
    for c in retry(chain.commitments, attempts=4):
        if c.block > cutoff_block:
            rejected[c.hotkey] = f"late: block {c.block} after cutoff block {cutoff_block}"
            continue
        try:
            if reveal_time_of(c.data_hex) < cutoff - 3:
                rejected[c.hotkey] = "sealed to reveal before the cutoff"
                continue
            f = opener(c.data_hex)
        except DrandUnavailable:
            raise
        except (PayloadError, ValueError) as e:
            rejected[c.hotkey] = f"unreadable: {type(e).__name__}"
            continue
        if f.round_id != cutoff:
            rejected[c.hotkey] = f"stale: forecast for round {f.round_id}"
            continue
        accepted[c.hotkey] = f.probs
    return accepted, rejected


def _load_ledger(path: Path) -> Ledger:
    return Ledger.from_json(json.loads(path.read_text())) if path.exists() else live_ledger()


def append_log(log_path: Path | None, rep: RoundReport, chain) -> None:
    if not log_path:
        return
    rec = {"v": LOG_VERSION, "network": getattr(chain, "network", "?"), "netuid": getattr(chain, "netuid", None),
           "round": rep.round_id, "cutoff_utc": datetime.fromtimestamp(rep.round_id, timezone.utc).isoformat(),
           "cutoff_ist": datetime.fromtimestamp(rep.round_id, IST).strftime("%d %b %Y, %H:%M IST"),
           "horizon_s": rep.horizon, "cutoff_block": rep.cutoff_block, "status": rep.status,
           "outcomes": dict(zip(COINS, rep.outcomes)) if rep.outcomes else {},
           "accepted": rep.accepted, "rejected": rep.rejected, "scores": rep.scores,
           "estimate": rep.skill, "weights": rep.weights}
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=str) + "\n")


def _compact(res) -> dict | str:
    """Short, loggable form of an SDK ExtrinsicResult."""
    if not hasattr(res, "success"):
        return str(res)[:300]
    ev = sorted({e.get("event_id", "") for e in (getattr(res, "events", None) or []) if isinstance(e, dict)} - {""})
    return {"success": bool(res.success), "message": str(getattr(res, "message", "")),
            "extrinsic_id": getattr(res, "extrinsic_id", None), "block_hash": getattr(res, "block_hash", None),
            "fee": str(getattr(res, "fee", "")), "events": [x for x in ev if "Weights" in x or "Commit" in x]}


def validate(chain, cutoff: int, horizon: int, interval: str, ledger_path: Path,
             cutoff_block: int | None = None, set_weights: bool = True,
             log_path: Path | None = None, opener=None, outcome_fn=None) -> RoundReport:
    if cutoff_block is None:
        cutoff_block = snapshot_cutoff(chain, cutoff)
    try:
        accepted, rejected = collect(chain, cutoff, cutoff_block, opener)
    except DrandUnavailable as e:
        rep = RoundReport(cutoff, horizon, cutoff_block, [], status=f"skipped: drand ({e})")
        append_log(log_path, rep, chain)
        return rep
    while time.time() < cutoff + horizon + 5:
        time.sleep(min(5.0, max(0.5, cutoff + horizon + 5 - time.time())))
    outcome_fn = outcome_fn or (lambda: market.outcomes(cutoff, horizon, interval))
    try:
        ys = retry(outcome_fn, attempts=3)
    except Exception as e:  # noqa: BLE001
        ys = [None] * len(COINS)
        rejected["_market"] = f"{type(e).__name__}"
    if all(y is None for y in ys):
        rep = RoundReport(cutoff, horizon, cutoff_block, ys, status="skipped: no outcomes",
                          accepted={k: list(v) for k, v in accepted.items()}, rejected=rejected)
        append_log(log_path, rep, chain)
        return rep
    hks = retry(chain.hotkeys, attempts=4)
    scores = score_round(accepted, ys, [h for h in hks if h != chain.owner])
    ledger = _load_ledger(ledger_path)
    ledger.update(scores)
    w = ledger.weights(list(hks), owner=chain.owner)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger.to_json(), indent=1))
    rep = RoundReport(cutoff, horizon, cutoff_block, ys, "scored", {k: list(v) for k, v in accepted.items()},
                      rejected, scores, {hk: ledger.estimate(hk) for hk in ledger.skill}, w)
    if set_weights:
        try:
            r = retry(lambda: chain.set_weights(w), attempts=3)
            rep.weights = {"set": w, "result": r if isinstance(r, dict) else _compact(r)}
        except Exception as e:  # noqa: BLE001
            rep.weights = {"set": w, "result": f"failed: {type(e).__name__}: {str(e)[:200]}"}
    append_log(log_path, rep, chain)
    return rep


__all__ = ["COINS", "DrandUnavailable", "RoundReport", "next_cutoff", "miner_submit", "snapshot_cutoff",
           "collect", "validate", "append_log"]
