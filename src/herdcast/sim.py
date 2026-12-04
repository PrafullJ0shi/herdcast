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
