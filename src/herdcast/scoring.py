"""The incentive mechanism: Brier skill, duplicate split, EMA, weights.

Fixed in PREREGISTRATION.md (v1) and PREREGISTRATION-v2.md (alpha 0.05 -> 0.01).
Pure Python, no chain access.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .protocol import clip

EMA_ALPHA = 0.01  # v2; v1 used 0.05 and failed A1


def coin_score(p: float, y: int) -> float:
    """Brier score of a coin flip minus the forecast's Brier score. Coin flip = 0."""
    p = clip(p)
    return (0.5 - y) ** 2 - (p - y) ** 2


def round_score(probs, outcomes) -> float:
    """Mean coin score over the coins that have an outcome (None = no outcome)."""
    pairs = [(p, y) for p, y in zip(probs, outcomes) if y is not None]
    if not pairs:
        return 0.0
    return sum(coin_score(p, y) for p, y in pairs) / len(pairs)


def _key(probs) -> tuple[int, ...]:
    return tuple(int(round(clip(p) * 100)) for p in probs)


def score_round(forecasts: dict[str, tuple[float, ...]], outcomes, hotkeys) -> dict[str, float]:
    """Score every hotkey for one round.

    ``forecasts`` holds only valid, on-time forecasts. Hotkeys without one score 0.
    Identical vectors (after rounding to 0.01) share one score equally.
    """
    groups: dict[tuple[int, ...], list[str]] = defaultdict(list)
    for hk, probs in forecasts.items():
        groups[_key(probs)].append(hk)
    out = {hk: 0.0 for hk in hotkeys}
    for key, members in groups.items():
        s = round_score([k / 100 for k in key], outcomes)
        for hk in members:
            out[hk] = s / len(members)
    return out


@dataclass
class Ledger:
    """Per-hotkey EMA of round scores."""

    alpha: float = EMA_ALPHA
    skill: dict[str, float] = field(default_factory=dict)
    rounds: int = 0

    def update(self, scores: dict[str, float]) -> None:
        for hk, s in scores.items():
            prev = self.skill.get(hk, 0.0)
            self.skill[hk] = (1 - self.alpha) * prev + self.alpha * s
        self.rounds += 1

    def weights(self, hotkeys, owner: str | None = None) -> dict[str, float]:
        pos = {hk: max(self.skill.get(hk, 0.0), 0.0) for hk in hotkeys}
        total = sum(pos.values())
        if total <= 0:
            return {hk: (1.0 if hk == owner else 0.0) for hk in hotkeys}
        return {hk: v / total for hk, v in pos.items()}

    def to_json(self) -> dict:
        return {"alpha": self.alpha, "rounds": self.rounds, "skill": self.skill}

    @classmethod
    def from_json(cls, d: dict) -> "Ledger":
        return cls(alpha=d.get("alpha", EMA_ALPHA), skill=dict(d.get("skill", {})),
                   rounds=int(d.get("rounds", 0)))
