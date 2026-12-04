"""Reference miners. They are baselines for the mechanism, not claimed edges."""
from __future__ import annotations

import json
import math
from pathlib import Path


def flat(_closes=None) -> float:
    """Always 0.5. Scores exactly 0 every round, so it never earns weight."""
    return 0.5


def momentum(closes: list[float], lookback: int, k: float, vol_window: int = 72) -> float:
    """p = 0.5 + k * tanh(z), z = L-hour log return / (rolling 1h std * sqrt(L)).

    ``closes`` are oldest first and end at the cutoff. Negative k is mean reversion.
    """
    if len(closes) < max(lookback, vol_window) + 1:
        return 0.5
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(len(closes) - vol_window, len(closes))]
    mu = sum(rets) / len(rets)
    sd = math.sqrt(sum((r - mu) ** 2 for r in rets) / max(len(rets) - 1, 1))
    if sd <= 0:
        return 0.5
    z = math.log(closes[-1] / closes[-1 - lookback]) / (sd * math.sqrt(lookback))
    return 0.5 + k * math.tanh(z)


def herd(p_long: float | None, k: float = 0.1) -> float:
    """Shadow/untested. p = 0.5 + k * (2 * p_long - 1) from screened traders' long share."""
    if p_long is None:
        return 0.5
    return 0.5 + k * (2 * float(p_long) - 1)


def latest_herd_lean(history_json: Path) -> dict[str, float]:
    """Latest long share per coin from a Herd of Top Traders history.json file."""
    rows = json.loads(Path(history_json).read_text())
    last = rows[-1]
    return {c: v.get("p") for c, v in last.items() if isinstance(v, dict)}
