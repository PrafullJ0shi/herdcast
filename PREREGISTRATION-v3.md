# herdcast — preregistration v3

Written after v2's experiment A failed A1 (17 of 20 seeds, needed 19) and before any v3
evaluation run. v1 and v2 stay unedited. The SHA-256 of this file is recorded in
docs/RESULTS.md.

Date: 4 December 2026.

## Diagnosis of v2

In every failing seed of v1 and v2 the spray hotkeys were paid 0. The skilled miner's moving
average was at or below 0, so nobody was paid. With alpha = 0.01 the average remembers about
200 rounds; the per-round noise (about 0.045) against a true edge of about 0.005 leaves a
few-percent chance that the average is below 0 at any moment.

## How the v3 setting was chosen (development seeds only)

`scripts/dev_explore_v3.py` ran the v2 simulation (skilled, flat, 20 spray; no clones) on
development seeds 100 to 299, which are never used for evaluation, with a 72-round gate.
Seeds where the skilled miner out-earned the sprayers (`docs/data/dev-explore-v3.json`):

| alpha | plain EMA | bias-corrected |
|---|---|---|
| 0.01 | 188 / 200 | 188 / 200 |
| 0.005 | 195 / 200 | 195 / 200 |
| 0.002 | 199 / 200 | 199 / 200 |
| 0.001 | 199 / 200 | 199 / 200 |

alpha = 0.002 was picked: the longest memory that reached 199 of 200 without going further.
Bias correction does not change the sign of the estimate, so it cannot change A1; it is kept
so that a new hotkey's estimate is its own mean, not its mean shrunk towards 0.

## Scoring rule v3 (the only changes from v2)

- EMA alpha 0.002 (about 500 rounds of memory, about 21 days at one round per hour).
- Skill estimate = EMA / (1 − (1 − alpha)^n), n = rounds the hotkey has been scored
  (a missing forecast is scored 0 and counts as a round).
- Gate: a hotkey with n < 72 gets weight 0.
- Unchanged: Brier skill against a coin flip, clipping, duplicate split, max(skill, 0)
  normalised, owner fallback, cutoff and seal rules.

## Experiment A, v3 (evaluation)

500 rounds, 4 coins, true probability q ~ Uniform(0.35, 0.65), y ~ Bernoulli(q), new seeds
2000 to 2019. Miners: `skilled` (q + Normal(0, 0.05)), `flat`, 5 `clones` of skilled,
20 `spray` (Uniform(0.02, 0.98)), plus two new ones:

- `lag-copier`: submits the skilled miner's vector from the previous round (forecasts are
  public after each cutoff, so this is the copy that sealing does not prevent).
- `late-skilled`: same skill as `skilled`, but registered at round 250.

The no-clones counterfactual for A2 is the same seed run without the 5 clones.

Pass lines, judged at round 500:
- A1: `skilled` share > combined share of the 20 spray hotkeys, in at least 19 of 20 seeds.
- A2: `skilled` + 5 clones ≤ 1.05 × `skilled` alone, all 20 seeds.
- A3: `flat` weight exactly 0, all 20 seeds.
- A4: spray hotkeys combined ≤ 0.05, all 20 seeds.
- A5: `lag-copier` ≤ 0.05, all 20 seeds.
- A6: `late-skilled` weight > 0 in at least 18 of 20 seeds.

Stated expectation: all six pass. A6 is the one most likely to fail (250 rounds of history).

## Experiment D, descriptive (no pass line)

Edge sweep on seeds 3000 to 3019, v3 rule, miners skilled + flat + 20 spray, skilled noise
standard deviation in {0.03, 0.05, 0.07, 0.09} (the smaller the noise, the bigger the edge).
Reported: seeds in which A1 holds, and the median first round at which `skilled` gets
positive weight.

## Limits stated in advance

- Outcomes in the simulation are independent across rounds; on real markets a lagged copy
  could carry information. A5 says nothing about that case.
- A 500-round memory reacts slowly when a miner's quality changes.
