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
    """Per-hotkey moving average of round scores.

    v1/v2: plain EMA starting at 0, no gate (``bias_correct=False, min_rounds=0``).
    v3: the EMA is divided by 1 - (1 - alpha)^n, n = rounds the hotkey has been scored
    (a weighted mean of its own history), and a hotkey gets no weight before ``min_rounds``.
    """

    alpha: float = EMA_ALPHA
    skill: dict[str, float] = field(default_factory=dict)
    rounds: int = 0
    bias_correct: bool = False
    min_rounds: int = 0
    n: dict[str, int] = field(default_factory=dict)

    def update(self, scores: dict[str, float]) -> None:
        for hk, s in scores.items():
            prev = self.skill.get(hk, 0.0)
            self.skill[hk] = (1 - self.alpha) * prev + self.alpha * s
            self.n[hk] = self.n.get(hk, 0) + 1
        self.rounds += 1

    def estimate(self, hk: str) -> float:
        raw = self.skill.get(hk, 0.0)
        k = self.n.get(hk, 0)
        if not self.bias_correct or k == 0:
            return raw
        return raw / (1 - (1 - self.alpha) ** k)

    def weights(self, hotkeys, owner: str | None = None) -> dict[str, float]:
        pos = {}
        for hk in hotkeys:
            eligible = self.n.get(hk, 0) >= self.min_rounds
            pos[hk] = max(self.estimate(hk), 0.0) if eligible else 0.0
        total = sum(pos.values())
        if total <= 0:
            return {hk: (1.0 if hk == owner else 0.0) for hk in hotkeys}
        return {hk: v / total for hk, v in pos.items()}

    def to_json(self) -> dict:
        return {"alpha": self.alpha, "rounds": self.rounds, "bias_correct": self.bias_correct,
                "min_rounds": self.min_rounds, "skill": self.skill, "n": self.n,
                "estimate": {hk: self.estimate(hk) for hk in self.skill}}

    @classmethod
    def from_json(cls, d: dict) -> "Ledger":
        return cls(alpha=d.get("alpha", EMA_ALPHA), skill=dict(d.get("skill", {})),
                   rounds=int(d.get("rounds", 0)), bias_correct=bool(d.get("bias_correct", False)),
                   min_rounds=int(d.get("min_rounds", 0)), n={k: int(v) for k, v in d.get("n", {}).items()})


# The rule the live validator uses (PREREGISTRATION-v3.md).
RULE_V3 = {"alpha": 0.002, "bias_correct": True, "min_rounds": 72}


def live_ledger() -> Ledger:
    return Ledger(**RULE_V3)
