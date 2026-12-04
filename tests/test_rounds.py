"""Round logic on the local chain, with sealing stubbed so the test needs no network."""
import time

import pytest

from herdcast import rounds
from herdcast.chain import LocalChain, TestnetChain
from herdcast.protocol import Forecast, encode


@pytest.fixture
def chain(tmp_path, monkeypatch):
    c = LocalChain(tmp_path / "chain.json", owner="owner")
    for hk in ("a", "b", "late"):
        c.register(hk)
    # stand-in for drand: "ciphertext" is the hex of "reveal_at|payload"
    monkeypatch.setattr(rounds, "seal", lambda f, t: (f"{t}|{encode(f)}".encode().hex(), 0))
    monkeypatch.setattr(rounds, "reveal_time_of", lambda h: int(bytes.fromhex(h).decode().split("|")[0]))
    from herdcast.protocol import decode
    monkeypatch.setattr(rounds, "open_sealed",
                        lambda h, wait=False, timeout=None: decode(bytes.fromhex(h).decode().split("|", 1)[1]))
    return c


def test_unregistered_hotkey_cannot_commit(chain):
    with pytest.raises(PermissionError):
        chain.commit("stranger", "00")


def test_late_stale_and_early_reveal_are_rejected(chain):
    cutoff = int(time.time()) + 3600
    rounds.miner_submit(chain, "a", cutoff, (0.6, 0.6, 0.6, 0.6))
    cut_block = chain.head()
    # b seals to reveal before the cutoff (readable early, so copyable)
    chain.commit("b", f"{cutoff - 600}|{encode(Forecast(cutoff, (0.6,) * 4))}".encode().hex())
    # late commits after the cutoff block
    chain.state["genesis"] -= 60
    chain._save()
    chain.commit("late", f"{cutoff}|{encode(Forecast(cutoff, (0.6,) * 4))}".encode().hex())
    acc, rej = rounds.collect(chain, cutoff, cut_block)
    assert list(acc) == ["a"]
    assert rej["b"].startswith("sealed to reveal before")
    assert rej["late"].startswith("late")


def test_stale_round_rejected(chain):
    cutoff = int(time.time()) + 3600
    rounds.miner_submit(chain, "a", cutoff - 3600 + 7200, (0.6,) * 4)  # forecast for another round
    acc, rej = rounds.collect(chain, cutoff, chain.head())
    assert "a" in rej and rej["a"].startswith("stale")


def test_testnet_refuses_mainnet():
    with pytest.raises(SystemExit):
        TestnetChain(1, "w", "/tmp", network="finney")
