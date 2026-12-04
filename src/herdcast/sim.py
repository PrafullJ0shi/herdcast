"""Experiment A (PREREGISTRATION.md): the scoring rule against cloning and spraying."""
from __future__ import annotations

import random

from .scoring import Ledger, score_round

ROUNDS, COINS_N, SEEDS = 500, 4, 20
N_CLONES, N_SPRAY = 5, 20


def run(seed: int, with_clones: bool = True, rounds: int = ROUNDS, alpha: float = 0.01) -> dict:
    rng = random.Random(seed)
    hotkeys = ["skilled", "flat"] + [f"spray-{i}" for i in range(N_SPRAY)]
    if with_clones:
        hotkeys += [f"clone-{i}" for i in range(N_CLONES)]
    ledger = Ledger(alpha=alpha)
    for _ in range(rounds):
        q = [rng.uniform(0.35, 0.65) for _ in range(COINS_N)]
        y = [1 if rng.random() < qi else 0 for qi in q]
        skilled = tuple(qi + rng.gauss(0, 0.05) for qi in q)
        f = {"skilled": skilled, "flat": (0.5,) * COINS_N}
        for i in range(N_SPRAY):
            f[f"spray-{i}"] = tuple(rng.uniform(0.02, 0.98) for _ in range(COINS_N))
        if with_clones:
            for i in range(N_CLONES):
                f[f"clone-{i}"] = skilled
        ledger.update(score_round(f, y, hotkeys))
    w = ledger.weights(hotkeys, owner=None)
    return {
        "skilled": w["skilled"],
        "flat": w["flat"],
        "spray_total": sum(w[f"spray-{i}"] for i in range(N_SPRAY)),
        "clone_group": w["skilled"] + sum(w.get(f"clone-{i}", 0.0) for i in range(N_CLONES)),
        "skill_skilled": ledger.skill["skilled"],
    }


PREREG = {"v1": {"alpha": 0.05, "first_seed": 0}, "v2": {"alpha": 0.01, "first_seed": 1000}}


def experiment_a(seeds: int = SEEDS, version: str = "v2") -> dict:
    cfg = PREREG[version]
    rows = []
    for s in range(cfg["first_seed"], cfg["first_seed"] + seeds):
        a = run(s, with_clones=True, alpha=cfg["alpha"])
        b = run(s, with_clones=False, alpha=cfg["alpha"])
        rows.append({"seed": s, "skilled_share": round(a["skilled"], 4),
                     "spray_share": round(a["spray_total"], 4),
                     "clone_group_share": round(a["clone_group"], 4),
                     "skilled_share_no_clones": round(b["skilled"], 4),
                     "flat_weight": a["flat"],
                     "A1": a["skilled"] > a["spray_total"],
                     "A2": a["clone_group"] <= 1.05 * b["skilled"],
                     "A3": a["flat"] == 0.0,
                     "A4": a["spray_total"] <= 0.05})
    n = len(rows)
    a1 = sum(r["A1"] for r in rows)
    a2 = sum(r["A2"] for r in rows)
    a3 = sum(r["A3"] for r in rows)
    a4 = sum(r["A4"] for r in rows)
    return {"prereg": version, **cfg, "seeds": n, "rounds": ROUNDS, "rows": rows,
            "A4": {"held": a4, "of": n, "pass": a4 == n},
            "A1": {"held": a1, "of": n, "pass": a1 >= 19},
            "A2": {"held": a2, "of": n, "pass": a2 == n},
            "A3": {"held": a3, "of": n, "pass": a3 == n}}


# ---- v3 (PREREGISTRATION-v3.md) ----------------------------------------------------------

V3 = {"alpha": 0.002, "bias_correct": True, "min_rounds": 72}


def _v3_ledger() -> Ledger:
    return Ledger(alpha=V3["alpha"], bias_correct=V3["bias_correct"], min_rounds=V3["min_rounds"])


def run_v3(seed: int, with_clones: bool = True, rounds: int = ROUNDS, noise: float = 0.05,
           extras: bool = True) -> dict:
    rng = random.Random(seed)
    ledger = _v3_ledger()
    prev_skilled = (0.5,) * COINS_N
    first_paid = None
    for t in range(rounds):
        hotkeys = ["skilled", "flat"] + [f"spray-{i}" for i in range(N_SPRAY)]
        if with_clones:
            hotkeys += [f"clone-{i}" for i in range(N_CLONES)]
        if extras:
            hotkeys.append("lag-copier")
            if t >= rounds // 2:
                hotkeys.append("late-skilled")
        q = [rng.uniform(0.35, 0.65) for _ in range(COINS_N)]
        y = [1 if rng.random() < qi else 0 for qi in q]
        skilled = tuple(qi + rng.gauss(0, noise) for qi in q)
        late = tuple(qi + rng.gauss(0, noise) for qi in q)
        f = {"skilled": skilled, "flat": (0.5,) * COINS_N}
        for i in range(N_SPRAY):
            f[f"spray-{i}"] = tuple(rng.uniform(0.02, 0.98) for _ in range(COINS_N))
        if with_clones:
            for i in range(N_CLONES):
                f[f"clone-{i}"] = skilled
        if extras:
            f["lag-copier"] = prev_skilled
            if t >= rounds // 2:
                f["late-skilled"] = late
        ledger.update(score_round(f, y, hotkeys))
        prev_skilled = skilled
        if first_paid is None and ledger.weights(hotkeys).get("skilled", 0) > 0:
            first_paid = t + 1
    w = ledger.weights(hotkeys, owner=None)
    return {
        "skilled": w["skilled"], "flat": w["flat"],
        "spray_total": sum(w[f"spray-{i}"] for i in range(N_SPRAY)),
        "clone_group": w["skilled"] + sum(w.get(f"clone-{i}", 0.0) for i in range(N_CLONES)),
        "lag_copier": w.get("lag-copier", 0.0), "late_skilled": w.get("late-skilled", 0.0),
        "skill_skilled": ledger.estimate("skilled"), "first_paid_round": first_paid,
    }


def experiment_a_v3(seeds: int = SEEDS) -> dict:
    rows = []
    for s in range(2000, 2000 + seeds):
        a = run_v3(s, with_clones=True)
        b = run_v3(s, with_clones=False)
        rows.append({"seed": s, "skilled_share": round(a["skilled"], 4), "spray_share": round(a["spray_total"], 4),
                     "clone_group_share": round(a["clone_group"], 4),
                     "skilled_share_no_clones": round(b["skilled"], 4), "flat_weight": a["flat"],
                     "lag_copier_share": round(a["lag_copier"], 4), "late_skilled_share": round(a["late_skilled"], 4),
                     "first_paid_round": a["first_paid_round"],
                     "A1": a["skilled"] > a["spray_total"], "A2": a["clone_group"] <= 1.05 * b["skilled"],
                     "A3": a["flat"] == 0.0, "A4": a["spray_total"] <= 0.05,
                     "A5": a["lag_copier"] <= 0.05, "A6": a["late_skilled"] > 0})
    n = len(rows)
    need = {"A1": 19, "A2": n, "A3": n, "A4": n, "A5": n, "A6": 18}
    out = {"prereg": "v3", **V3, "seeds": n, "first_seed": 2000, "rounds": ROUNDS, "rows": rows}
    for k, m in need.items():
        held = sum(r[k] for r in rows)
        out[k] = {"held": held, "of": n, "need": m, "pass": held >= m}
    return out


def experiment_d(seeds: int = SEEDS) -> dict:
    out = {"prereg": "v3", "first_seed": 3000, "seeds": seeds, "rows": []}
    for noise in (0.03, 0.05, 0.07, 0.09):
        held, firsts = 0, []
        for s in range(3000, 3000 + seeds):
            r = run_v3(s, with_clones=False, noise=noise, extras=False)
            held += r["skilled"] > r["spray_total"]
            firsts.append(r["first_paid_round"])
        paid = sorted(x for x in firsts if x is not None)
        med = paid[len(paid) // 2] if paid else None
        edge = 0.0075 - noise ** 2  # expected round score of the skilled miner
        out["rows"].append({"noise_sd": noise, "expected_edge": round(edge, 5), "A1_held": held,
                            "median_first_paid_round": med, "never_paid": firsts.count(None)})
    return out
