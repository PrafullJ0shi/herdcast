"""Failure handling: drand down, market down, chain flakiness, and the round log format."""
import json
import time

import pytest

from herdcast import rounds
from herdcast.chain import LocalChain
from herdcast.protocol import Forecast, decode, encode
from herdcast.retry import retry
from herdcast.scoring import Ledger, live_ledger


@pytest.fixture
def chain(tmp_path, monkeypatch):
    c = LocalChain(tmp_path / "chain.json", owner="owner")
    c.register("a")
    monkeypatch.setattr(rounds, "seal", lambda f, t: (f"{t}|{encode(f)}".encode().hex(), 0))
    monkeypatch.setattr(rounds, "reveal_time_of", lambda h: int(bytes.fromhex(h).decode().split("|")[0]))
    return c


def _opener(h):
    return decode(bytes.fromhex(h).decode().split("|", 1)[1])


def _down(h):
    raise rounds.DrandUnavailable("ConnectionError")


def test_drand_down_skips_round_without_touching_scores(chain, tmp_path):
    cutoff = int(time.time()) + 3600
    rounds.miner_submit(chain, "a", cutoff, (0.6,) * 4)
    log = tmp_path / "rounds.jsonl"
    rep = rounds.validate(chain, cutoff - 3600 * 2, 1, "1m", tmp_path / "ledger.json", cutoff_block=chain.head(),
                          log_path=log, opener=_down)
    assert rep.status.startswith("skipped: drand")
    assert not (tmp_path / "ledger.json").exists()
    rec = json.loads(log.read_text().splitlines()[0])
    assert rec["v"] == 1 and rec["status"].startswith("skipped: drand")


def test_market_down_skips_round(chain, tmp_path):
    cutoff = int(time.time()) - 10
    log = tmp_path / "rounds.jsonl"
    rep = rounds.validate(chain, cutoff, 1, "1m", tmp_path / "ledger.json", cutoff_block=chain.head(),
                          log_path=log, opener=_opener, outcome_fn=lambda: [None] * 4)
    assert rep.status == "skipped: no outcomes"


def test_scored_round_logs_every_field(chain, tmp_path):
    cutoff = int(time.time()) + 2
    rounds.miner_submit(chain, "a", cutoff, (0.7, 0.3, 0.5, 0.5))
    log = tmp_path / "rounds.jsonl"
    rep = rounds.validate(chain, cutoff, 1, "1m", tmp_path / "ledger.json", cutoff_block=chain.head(),
                          log_path=log, opener=_opener, outcome_fn=lambda: [1, 0, None, 1])
    assert rep.status == "scored" and rep.scores["a"] > 0
    rec = json.loads(log.read_text().splitlines()[-1])
    for k in ("v", "network", "round", "cutoff_utc", "cutoff_ist", "cutoff_block", "status", "outcomes",
              "accepted", "rejected", "scores", "estimate", "weights"):
        assert k in rec
    assert rec["outcomes"] == {"BTC": 1, "ETH": 0, "SOL": None, "HYPE": 1}
    # the 72-round gate: one good round pays nobody yet, so weight goes to the owner
    assert rec["weights"]["set"]["owner"] == 1.0


def test_retry_recovers_then_gives_up():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("blip")
        return "ok"
    assert retry(flaky, attempts=4, base=0) == "ok"
    with pytest.raises(ConnectionError):
        retry(lambda: (_ for _ in ()).throw(ConnectionError("down")), attempts=2, base=0)


def test_v3_gate_and_bias_correction():
    led = Ledger(alpha=0.002, bias_correct=True, min_rounds=3)
    for _ in range(2):
        led.update({"a": 0.01})
    assert led.weights(["owner", "a"], owner="owner") == {"owner": 1.0, "a": 0.0}
    led.update({"a": 0.01})
    assert led.estimate("a") == pytest.approx(0.01)
    assert led.weights(["owner", "a"], owner="owner")["a"] == 1.0


def test_live_ledger_is_v3():
    led = live_ledger()
    assert (led.alpha, led.bias_correct, led.min_rounds) == (0.002, True, 72)
    assert Ledger.from_json(led.to_json()).min_rounds == 72
