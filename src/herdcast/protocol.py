"""Forecast payloads and drand timelock sealing.

A payload is a short text line: ``hc1|<round>|<p_btc>,<p_eth>,<p_sol>,<p_hype>`` with each
probability in whole percent (2..98). The round id is the round's cutoff time in unix
seconds. The sealed form is drand quicknet timelock ciphertext, revealed at the cutoff.
"""
from __future__ import annotations

from dataclasses import dataclass

COINS = ("BTC", "ETH", "SOL", "HYPE")
VERSION = "hc1"
P_MIN, P_MAX = 0.02, 0.98


class PayloadError(ValueError):
    """A payload that does not follow the hc1 format."""


@dataclass(frozen=True)
class Forecast:
    round_id: int
    probs: tuple[float, ...]  # one per coin in COINS order

    def __post_init__(self) -> None:
        if len(self.probs) != len(COINS):
            raise PayloadError(f"need {len(COINS)} probabilities, got {len(self.probs)}")


def clip(p: float) -> float:
    return min(P_MAX, max(P_MIN, float(p)))


def encode(f: Forecast) -> str:
    pct = ",".join(str(int(round(clip(p) * 100))) for p in f.probs)
    return f"{VERSION}|{int(f.round_id)}|{pct}"


def decode(text: str | bytes) -> Forecast:
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="strict")
    parts = text.strip().split("|")
    if len(parts) != 3 or parts[0] != VERSION:
        raise PayloadError(f"not an {VERSION} payload")
    try:
        round_id = int(parts[1])
        probs = tuple(int(x) / 100 for x in parts[2].split(","))
    except ValueError as e:
        raise PayloadError(str(e)) from e
    if any(not (0 <= p <= 1) for p in probs):
        raise PayloadError("probability out of range")
    return Forecast(round_id, tuple(clip(p) for p in probs))


def seal(f: Forecast, reveal_at_unix: int) -> tuple[str, int]:
    """Timelock-encrypt a forecast to the drand round at ``reveal_at_unix``.

    Returns (ciphertext hex, drand reveal round). Pure local cryptography.
    """
    from datetime import datetime, timezone

    from bittensor import timelock

    when = datetime.fromtimestamp(reveal_at_unix, tz=timezone.utc)
    sealed = timelock.encrypt(encode(f), reveal_at=when)
    return sealed.hex(), int(sealed.reveal_round)


def reveal_time_of(ciphertext_hex: str) -> int:
    """Unix time at which a sealed payload becomes readable (read from the ciphertext)."""
    from bittensor import timelock

    try:
        t = timelock.Timelocked.parse(ciphertext_hex)
    except Exception as e:  # noqa: BLE001 - any parse failure means a bad payload
        raise PayloadError(f"cannot parse ciphertext: {e}") from e
    return int(t.reveal_at.timestamp())


def open_sealed(ciphertext_hex: str, wait: bool = False, timeout: float | None = None) -> Forecast:
    from bittensor import timelock

    plain = timelock.decrypt(ciphertext_hex, wait=wait, timeout=timeout)
    return decode(plain)
