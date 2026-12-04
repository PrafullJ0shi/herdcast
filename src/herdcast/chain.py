"""Chain access: a local file-backed chain for tests and demos, and the Bittensor testnet.

Both expose the same five calls, so the miner and validator code never branch on network.
Mainnet (finney) is refused.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path

CHANNEL = 7          # commitment channel herdcast uses on mechanism 0
BLOCK_SECONDS = 12   # local chain block time
REFUSED = {"finney", "main", "mainnet", "archive"}


@dataclass
class Commitment:
    hotkey: str
    block: int
    data_hex: str


class LocalChain:
    """A single-file stand-in for a subnet: uids, commitments, weights. No consensus."""

    network = "local"

    def __init__(self, path: Path, netuid: int = 1, owner: str = "owner"):
        self.path = Path(path)
        self.netuid = netuid
        if self.path.exists():
            self.state = json.loads(self.path.read_text())
        else:
            self.state = {"netuid": netuid, "genesis": int(time.time()), "owner": owner,
                          "uids": [owner], "commitments": {}, "weights": []}
            self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=1))
        os.replace(tmp, self.path)

    def _reload(self) -> None:
        self.state = json.loads(self.path.read_text())

    @property
    def owner(self) -> str:
        return self.state["owner"]

    def head(self) -> int:
        return (int(time.time()) - self.state["genesis"]) // BLOCK_SECONDS + 1

    def register(self, hotkey: str) -> int:
        self._reload()
        if hotkey not in self.state["uids"]:
            self.state["uids"].append(hotkey)
            self._save()
        return self.state["uids"].index(hotkey)

    def hotkeys(self) -> list[str]:
        self._reload()
        return list(self.state["uids"])

    def commit(self, hotkey: str, data_hex: str) -> int:
        self._reload()
        if hotkey not in self.state["uids"]:
            raise PermissionError("hotkey is not registered on this subnet")
        if len(bytes.fromhex(data_hex)) > 512:
            raise ValueError("commitment over 512 bytes")
        b = self.head()
        self.state["commitments"][hotkey] = asdict(Commitment(hotkey, b, data_hex))
        self._save()
        return b

    def commitments(self) -> list[Commitment]:
        self._reload()
        return [Commitment(**c) for c in self.state["commitments"].values()]

    def set_weights(self, weights: dict[str, float]) -> dict:
        self._reload()
        uids = self.state["uids"]
        rec = {"block": self.head(), "uids": [uids.index(h) for h in weights],
               "weights": [round(w, 6) for w in weights.values()]}
        self.state["weights"].append(rec)
        self._save()
        return rec


class TestnetChain:
    """The public Bittensor testnet through the official SDK (bittensor 11.x).

    Signing needs a wallet created for testnet only; its coldkey password comes from
    BT_WALLET_PASSWORD. Nothing here can target mainnet.
    """

    __test__ = False  # not a pytest class

    network = "test"

    def __init__(self, netuid: int, wallet_name: str, wallet_path: str, owner_hotkey: str = "owner",
                 network: str = "test"):
        if network.lower() in REFUSED or "finney" in network.lower():
            raise SystemExit("herdcast refuses mainnet. Use --network test.")
        import bittensor as bt

        self.bt = bt
        self.sub = bt.Subtensor(network)
        self.netuid = netuid
        self.wallet_name, self.wallet_path = wallet_name, wallet_path
        self._owner = owner_hotkey

    def wallet(self, hotkey_name: str):
        return self.bt.Wallet(self.wallet_name, hotkey_name, path=self.wallet_path)

    @property
    def owner(self) -> str:
        return self.wallet(self._owner).hotkey.ss58_address

    def head(self) -> int:
        return int(self.sub.block)

    def hotkeys(self) -> list[str]:
        """Hotkeys in uid order (index = uid)."""
        mg = self.sub.subnets.metagraph(netuid=self.netuid)
        if hasattr(mg, "neurons"):
            return [n.hotkey for n in sorted(mg.neurons, key=lambda n: int(getattr(n, "uid", 0)))]
        return list(mg.hotkeys)

    def register(self, hotkey_name: str):
        w = self.wallet(hotkey_name)
        return self.sub.execute(self.bt.BurnedRegister(netuid=self.netuid), w)

    def commit(self, hotkey_name: str, data_hex: str):
        w = self.wallet(hotkey_name)
        intent = self.bt.SetChannelCommitment(netuid=self.netuid, mechid=0, channel=CHANNEL,
                                              data=data_hex, encoding="hex", max_burn_tao=0)
        return self.sub.execute(intent, w)

    def commitments(self) -> list[Commitment]:
        out = []
        for hk in self.hotkeys():
            rec = self.sub.identity.channel_commitment(netuid=self.netuid, mechid=0,
                                                       channel=CHANNEL, hotkey_ss58=hk)
            c = _parse_channel_record(hk, rec)
            if c:
                out.append(c)
        return out

    def set_weights(self, weights: dict[str, float]) -> object:
        hks = self.hotkeys()
        uids = [hks.index(h) for h in weights if h in hks]
        vals = [weights[h] for h in weights if h in hks]
        return self.sub.execute(self.bt.SetWeights(netuid=self.netuid, uids=uids, weights=vals),
                                self.wallet(self._owner))


def _parse_channel_record(hotkey: str, rec) -> Commitment | None:
    """Pull (block, bytes) out of a channel-commitment read. Tolerant of dict or object."""
    if not rec:
        return None
    get = (lambda k: rec.get(k)) if isinstance(rec, dict) else (lambda k: getattr(rec, k, None))
    block = get("block")
    data = get("data") or get("info") or get("fields")
    if isinstance(data, (list, tuple)) and data:
        data = data[0]
    if isinstance(data, dict):
        data = next(iter(data.values()))
    if isinstance(data, (bytes, bytearray)):
        data = bytes(data).hex()
    if isinstance(data, str):
        if data.startswith("0x"):
            data = data[2:]
        elif not _is_hex(data):  # the SDK renders bytes as UTF-8 text when they happen to decode
            data = data.encode("utf-8").hex()
    if not block or not isinstance(data, str) or not data:
        return None
    return Commitment(hotkey, int(block), data)


def _is_hex(s: str) -> bool:
    return len(s) % 2 == 0 and all(ch in "0123456789abcdefABCDEF" for ch in s)
