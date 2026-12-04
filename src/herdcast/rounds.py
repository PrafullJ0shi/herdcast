"""One round, end to end: miners seal and commit, the validator opens, scores and sets weights."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import market
from .protocol import COINS, Forecast, PayloadError, open_sealed, reveal_time_of, seal
from .scoring import Ledger, score_round


@dataclass
class RoundReport:
    round_id: int
    horizon: int
    cutoff_block: int
    outcomes: list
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
    res = chain.commit(hotkey, ct)
    return {"hotkey": hotkey, "round": cutoff, "drand_round": drand_round, "bytes": len(ct) // 2,
            "result": res if isinstance(res, int) else str(res)}


def snapshot_cutoff(chain, cutoff: int) -> int:
    """Validator: wait for the cutoff, then record the chain head. Later blocks do not count."""
    while time.time() < cutoff:
        time.sleep(min(1.0, cutoff - time.time()))
    return chain.head()


def collect(chain, cutoff: int, cutoff_block: int) -> tuple[dict, dict]:
    accepted, rejected = {}, {}
    for c in chain.commitments():
        if c.block > cutoff_block:
            rejected[c.hotkey] = f"late: block {c.block} after cutoff block {cutoff_block}"
            continue
        try:
            if reveal_time_of(c.data_hex) < cutoff - 3:
                rejected[c.hotkey] = "sealed to reveal before the cutoff"
                continue
            f = open_sealed(c.data_hex, wait=True, timeout=30)
        except (PayloadError, Exception) as e:  # noqa: BLE001
            rejected[c.hotkey] = f"unreadable: {type(e).__name__}"
            continue
        if f.round_id != cutoff:
            rejected[c.hotkey] = f"stale: forecast for round {f.round_id}"
            continue
        accepted[c.hotkey] = f.probs
    return accepted, rejected


def validate(chain, cutoff: int, horizon: int, interval: str, ledger_path: Path,
             cutoff_block: int | None = None, set_weights: bool = True) -> RoundReport:
    if cutoff_block is None:
        cutoff_block = snapshot_cutoff(chain, cutoff)
    accepted, rejected = collect(chain, cutoff, cutoff_block)
    while time.time() < cutoff + horizon + 5:
        time.sleep(min(5.0, max(0.5, cutoff + horizon + 5 - time.time())))
    ys = market.outcomes(cutoff, horizon, interval)
    hks = chain.hotkeys()
    scores = score_round(accepted, ys, [h for h in hks if h != chain.owner])
    ledger = Ledger.from_json(json.loads(ledger_path.read_text())) if ledger_path.exists() else Ledger()
    ledger.update(scores)
    w = ledger.weights([h for h in hks], owner=chain.owner)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger.to_json(), indent=1))
    rep = RoundReport(cutoff, horizon, cutoff_block, ys, {k: list(v) for k, v in accepted.items()},
                      rejected, scores, dict(ledger.skill), w)
    if set_weights:
        r = chain.set_weights(w)
        rep.weights = {"set": w, "result": r if isinstance(r, dict) else str(r)}
    return rep


__all__ = ["COINS", "RoundReport", "next_cutoff", "miner_submit", "snapshot_cutoff", "collect", "validate"]
