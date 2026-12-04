"""herdcast command line.

  herdcast sim                         experiment A, writes docs/data/experiment-a.json
  herdcast backtest [--herd FILE]      experiments B and C on Hyperliquid candles
  herdcast demo                        3 one-minute rounds on a local chain, real drand + prices
  herdcast deploy --network test       testnet checks; --execute to create the subnet
  herdcast activate / register         start_call and miner registration (dry run unless --execute)
  herdcast mine / validate             one live round on testnet
  herdcast status --netuid N           read the testnet subnet
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path

from . import __version__

DATA = Path("docs/data")
WALLET_PATH = os.environ.get("HERDCAST_WALLET_PATH", str(Path.home() / ".bittensor" / "wallets"))


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=str))
    print(f"wrote {path}")


def _ist(ts: float) -> str:
    from datetime import datetime, timedelta, timezone
    return datetime.fromtimestamp(ts, tz=timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %H:%M IST")


def cmd_sim(a) -> int:
    from .sim import experiment_a, experiment_a_v3, experiment_d
    if a.prereg == "v3":
        r = experiment_a_v3(a.seeds)
        _write(DATA / "experiment-a-v3.json", r)
        for h in ("A1", "A2", "A3", "A4", "A5", "A6"):
            print(f"{h}: held in {r[h]['held']} of {r[h]['of']} seeds (need {r[h]['need']}) -> "
                  f"{'PASS' if r[h]['pass'] else 'FAIL'}")
        d = experiment_d(a.seeds)
        _write(DATA / "experiment-d.json", d)
        for row in d["rows"]:
            print(f"D: noise {row['noise_sd']}, edge {row['expected_edge']:+.4f}: A1 in {row['A1_held']} of 20, "
                  f"median first paid round {row['median_first_paid_round']}, never paid {row['never_paid']}")
        return 0
    r = experiment_a(a.seeds, a.prereg)
    _write(DATA / f"experiment-a-{a.prereg}.json", r)
    for h in ("A1", "A2", "A3", "A4"):
        print(f"{h}: held in {r[h]['held']} of {r[h]['of']} seeds -> {'PASS' if r[h]['pass'] else 'FAIL'}")
    return 0


def cmd_backtest(a) -> int:
    from .backtest import experiment_b, experiment_c
    cache = Path(a.cache)
    b = experiment_b(cache, a.perms)
    _write(DATA / "experiment-b.json", b)
    print(f"B: frozen L={b['frozen']['L']} k={b['frozen']['k']}, out-of-sample mean score "
          f"{b['oos_mean_score']:+.6f}, permutation p {b['perm_p']:.3f} -> {'PASS' if b['B1']['pass'] else 'FAIL'}")
    if a.herd:
        c = experiment_c(Path(a.herd), cache)
        _write(DATA / "experiment-c.json", c)
        print("C (shadow/untested):", json.dumps(c["coins"]))
    return 0


def _demo_probs(kind: str, interval: str, cutoff: int, lean: dict | None):
    from . import market
    from .miners import flat, herd, momentum
    from .protocol import COINS
    if kind == "flat":
        return tuple(flat() for _ in COINS)
    if kind == "herd":
        return tuple(herd((lean or {}).get(c)) for c in COINS)
    L, k = _frozen_momentum()
    step = market.INTERVAL_SECONDS[interval]
    out = []
    for c in COINS:
        closes = market.last_closes(c, interval, cutoff // step * step - step, 100)
        out.append(momentum(closes, L, k, 72))
    return tuple(out)


def _frozen_momentum() -> tuple[int, float]:
    """The rule frozen in-sample by experiment B; (1, -0.05) if that file is missing."""
    f = DATA / "experiment-b.json"
    if f.exists():
        b = json.loads(f.read_text())["frozen"]
        return int(b["L"]), float(b["k"])
    return 1, -0.05


def cmd_demo(a) -> int:
    from .chain import LocalChain
    from .market import INTERVAL_SECONDS
    from .miners import latest_herd_lean
    from .rounds import miner_submit, next_cutoff, snapshot_cutoff, validate

    horizon = INTERVAL_SECONDS[a.interval]
    run_dir = Path(a.out)
    run_dir.mkdir(parents=True, exist_ok=True)
    for old in ("local-chain.json", "ledger.json", "rounds.jsonl"):
        (run_dir / old).unlink(missing_ok=True)
    log_path = run_dir / "rounds.jsonl"
    chain = LocalChain(run_dir / "local-chain.json", owner="owner")
    for hk in ("flat", "momentum", "herd", "momentum-twin", "late-copier"):
        chain.register(hk)
    lean = latest_herd_lean(Path(a.herd)) if a.herd and Path(a.herd).exists() else None
    ledger = run_dir / "ledger.json"
    reports = []
    for n in range(a.rounds):
        cutoff = next_cutoff(horizon, min_lead=45)
        print(f"round {n + 1}: cutoff {_ist(cutoff)}, horizon {horizon}s")
        subs = []
        for hk in ("flat", "momentum", "herd"):
            subs.append(miner_submit(chain, hk, cutoff, _demo_probs(hk, a.interval, cutoff, lean)))
        mom = _demo_probs("momentum", a.interval, cutoff, lean)
        subs.append(miner_submit(chain, "momentum-twin", cutoff, mom))  # identical vector
        cut_block = snapshot_cutoff(chain, cutoff)

        def late():  # copies after the cutoff (the earliest it could read anything); must be rejected
            time.sleep(15)
            from .protocol import Forecast, seal
            ct, _ = seal(Forecast(cutoff, mom), int(time.time()) + 6)  # a seal must open in the future
            chain.commit("late-copier", ct)
        t = threading.Thread(target=late)
        t.start()
        t.join()
        rep = validate(chain, cutoff, horizon, a.interval, ledger, cutoff_block=cut_block, log_path=log_path)
        rep_j = rep.to_json()
        rep_j["submissions"] = subs
        rep_j["cutoff_ist"] = _ist(cutoff)
        reports.append(rep_j)
        print(json.dumps({"outcomes": rep.outcomes, "scores": rep.scores, "rejected": rep.rejected}, indent=1))
    _write(DATA / "local-demo.json", {"version": __version__, "interval": a.interval, "rounds": reports,
                                      "herd_lean": lean, "note": "local chain; real drand timelock; real Hyperliquid prices"})
    (DATA / "local-rounds.jsonl").write_text(log_path.read_text())
    print(f"wrote {DATA / 'local-rounds.jsonl'} (round log, format in docs/ROUND-LOG.md)")
    return 0


def _testnet(a):
    from .chain import TestnetChain
    return TestnetChain(a.netuid, a.wallet, a.wallet_path, owner_hotkey=a.owner_hotkey, network=a.network)


def cmd_deploy(a) -> int:
    if a.network != "test":
        raise SystemExit("herdcast refuses mainnet. Use --network test.")
    import bittensor as bt
    sub = bt.Subtensor("test")
    w = bt.Wallet(a.wallet, a.owner_hotkey, path=a.wallet_path)
    cold = w.coldkeypub.ss58_address
    bal = sub.balances.get(cold)
    cost = sub.subnets.subnet_registration_cost()
    plan = sub.plan(bt.RegisterSubnet(), w)
    rec = {"checked_at_ist": _ist(time.time()), "block": int(sub.block), "network": "test",
           "coldkey": cold, "owner_hotkey": w.hotkey.ss58_address, "balance": str(bal),
           "subnet_registration_cost": str(cost), "plan_fee": str(plan.fee),
           "plan_warnings": list(plan.warnings), "plan_violations": list(plan.violations)}
    print(json.dumps(rec, indent=1))
    if not a.execute:
        _write(DATA / "testnet-precheck.json", rec)
        print("dry run only. Add --execute to register the subnet.")
        return 0
    need = float(cost.tao) + 0.05
    if float(bal.tao) < need:
        print(f"balance {bal} is below the {need:.3f} test TAO needed. Fund the coldkey {cold} on testnet first.")
        return 2
    res = sub.execute(bt.RegisterSubnet(), w)
    print(res)
    out = {**rec, "success": bool(getattr(res, "success", False)), "message": str(getattr(res, "message", "")),
           "netuid": _netuid_from(res), "extrinsic_id": getattr(res, "extrinsic_id", None),
           "block_hash": getattr(res, "block_hash", None), "explorer_url": getattr(res, "explorer_url", None),
           "fee": str(getattr(res, "fee", ""))}
    _write(DATA / "testnet-deploy.json", out)
    return 0 if getattr(res, "success", False) else 1


def _netuid_from(res):
    """The new netuid from a RegisterSubnet result: its data, else the NetworkAdded event."""
    import re
    data = getattr(res, "data", None) or {}
    if isinstance(data, dict) and data.get("netuid") is not None:
        return int(data["netuid"])
    for ev in getattr(res, "events", None) or []:
        s = str(ev)
        if "NetworkAdded" in s:
            m = re.search(r"NetworkAdded\D*(\d+)", s)
            if m:
                return int(m.group(1))
    return None


def cmd_mine(a) -> int:
    from .market import INTERVAL_SECONDS
    from .miners import latest_herd_lean
    from .rounds import miner_submit, next_cutoff
    chain = _testnet(a)
    horizon = INTERVAL_SECONDS[a.interval]
    while True:
        cutoff = next_cutoff(horizon, min_lead=a.lead)
        if a.loop:
            time.sleep(max(0.0, cutoff - a.lead - time.time()))
        try:
            lean = latest_herd_lean(Path(a.herd)) if a.herd else None
            probs = _demo_probs(a.kind, a.interval, cutoff, lean)
            r = miner_submit(chain, a.hotkey, cutoff, probs)
            r["submitted_ist"] = _ist(time.time())
            print(json.dumps(r, default=str), flush=True)
        except Exception as e:  # noqa: BLE001 - a loop must survive one bad round
            print(json.dumps({"round": cutoff, "hotkey": a.hotkey, "error": f"{type(e).__name__}: {str(e)[:200]}"}),
                  flush=True)
            if not a.loop:
                return 1
        if not a.loop:
            return 0
        time.sleep(max(0.0, cutoff - time.time()) + 1)


def cmd_validate(a) -> int:
    from .market import INTERVAL_SECONDS
    from .rounds import next_cutoff, snapshot_cutoff, validate
    chain = _testnet(a)
    horizon = INTERVAL_SECONDS[a.interval]
    lock = threading.Lock()

    def score(cutoff, cb):
        with lock:
            rep = validate(chain, cutoff, horizon, a.interval, Path(a.ledger), cutoff_block=cb,
                           set_weights=not a.no_weights, log_path=Path(a.log))
        print(json.dumps({"round": cutoff, "status": rep.status, "accepted": list(rep.accepted),
                          "rejected": rep.rejected, "scores": rep.scores}, default=str), flush=True)

    while True:
        cutoff = a.cutoff or next_cutoff(horizon, min_lead=0)
        cb = snapshot_cutoff(chain, cutoff)
        print(json.dumps({"round": cutoff, "cutoff_ist": _ist(cutoff), "cutoff_block": cb}), flush=True)
        t = threading.Thread(target=score, args=(cutoff, cb), daemon=False)
        t.start()
        if not a.loop:
            t.join()
            return 0
        time.sleep(2)


def _exec(a, intent, hotkey: str, record: str) -> int:
    if a.network != "test":
        raise SystemExit("herdcast refuses mainnet. Use --network test.")
    import bittensor as bt
    sub = bt.Subtensor("test")
    w = bt.Wallet(a.wallet, hotkey, path=a.wallet_path)
    plan = sub.plan(intent, w)
    print(plan)
    if not a.execute:
        print("dry run only. Add --execute to submit.")
        return 0
    res = sub.execute(intent, w)
    print(res)
    path = DATA / "testnet-log.json"
    log = json.loads(path.read_text()) if path.exists() else []
    log.append({"at_ist": _ist(time.time()), "step": record, "hotkey": w.hotkey.ss58_address,
                "netuid": a.netuid, "result": str(res)})
    _write(path, log)
    return 0 if getattr(res, "success", False) else 1


def cmd_activate(a) -> int:
    import bittensor as bt
    return _exec(a, bt.StartCall(netuid=a.netuid), a.owner_hotkey, "start_call")


def cmd_register(a) -> int:
    import bittensor as bt
    return _exec(a, bt.BurnedRegister(netuid=a.netuid), a.hotkey, f"burned_register {a.hotkey}")


def cmd_status(a) -> int:
    chain = _testnet(a)
    sub = chain.sub
    info = {"netuid": a.netuid, "block": chain.head(), "hotkeys": chain.hotkeys()}
    for name in ("commit_reveal_enabled", "burn"):
        try:
            info[name] = str(sub.read(name, netuid=a.netuid))
        except Exception as e:  # noqa: BLE001
            info[name] = f"unreadable: {type(e).__name__}"
    print(json.dumps(info, indent=1, default=str))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="herdcast", description=__doc__.splitlines()[0])
    p.add_argument("--version", action="version", version=f"herdcast {__version__}")
    s = p.add_subparsers(dest="cmd", required=True)

    x = s.add_parser("sim", help="experiment A")
    x.add_argument("--seeds", type=int, default=20)
    x.add_argument("--prereg", default="v3", choices=["v1", "v2", "v3"])
    x.set_defaults(fn=cmd_sim)

    x = s.add_parser("backtest", help="experiments B and C")
    x.add_argument("--cache", default="docs/data/candles")
    x.add_argument("--perms", type=int, default=1000)
    x.add_argument("--herd", help="Herd of Top Traders history.json (optional)")
    x.set_defaults(fn=cmd_backtest)

    x = s.add_parser("demo", help="rounds on a local chain")
    x.add_argument("--rounds", type=int, default=3)
    x.add_argument("--interval", default="1m", choices=["1m", "5m", "15m", "1h"])
    x.add_argument("--out", default="runs/demo")
    x.add_argument("--herd", help="Herd of Top Traders history.json (optional)")
    x.set_defaults(fn=cmd_demo)

    def net(x):
        x.add_argument("--network", default="test")
        x.add_argument("--netuid", type=int, default=0)
        x.add_argument("--wallet", default="herdcast")
        x.add_argument("--wallet-path", default=WALLET_PATH)
        x.add_argument("--owner-hotkey", default="owner")

    x = s.add_parser("deploy", help="testnet checks and subnet registration")
    net(x)
    x.add_argument("--execute", action="store_true")
    x.set_defaults(fn=cmd_deploy)

    x = s.add_parser("mine", help="publish one sealed forecast on testnet")
    net(x)
    x.add_argument("--hotkey", required=True)
    x.add_argument("--kind", default="momentum", choices=["flat", "momentum", "herd"])
    x.add_argument("--interval", default="1h", choices=["5m", "15m", "1h"])
    x.add_argument("--herd")
    x.add_argument("--lead", type=int, default=120, help="seconds before the cutoff to submit")
    x.add_argument("--loop", action="store_true", help="submit every round until stopped")
    x.set_defaults(fn=cmd_mine)

    x = s.add_parser("validate", help="score one round on testnet and set weights")
    net(x)
    x.add_argument("--interval", default="1h", choices=["5m", "15m", "1h"])
    x.add_argument("--cutoff", type=int)
    x.add_argument("--ledger", default="runs/testnet-ledger.json")
    x.add_argument("--log", default="docs/data/testnet-rounds.jsonl")
    x.add_argument("--no-weights", action="store_true")
    x.add_argument("--loop", action="store_true", help="validate every round until stopped")
    x.set_defaults(fn=cmd_validate)

    x = s.add_parser("activate", help="start_call for a new testnet subnet")
    net(x)
    x.add_argument("--execute", action="store_true")
    x.set_defaults(fn=cmd_activate)

    x = s.add_parser("register", help="burned registration of a hotkey on the testnet subnet")
    net(x)
    x.add_argument("--hotkey", required=True)
    x.add_argument("--execute", action="store_true")
    x.set_defaults(fn=cmd_register)

    x = s.add_parser("status", help="read the testnet subnet")
    net(x)
    x.set_defaults(fn=cmd_status)

    a = p.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
