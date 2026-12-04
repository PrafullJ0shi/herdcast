# herdcast — preregistration v2

Written after experiment A of v1 failed its pass line A1 (16 of 20 seeds, needed 19), and
before any v2 run. v1 stays unedited in PREREGISTRATION.md. The SHA-256 of this file is
recorded in docs/RESULTS.md.

Date: 4 December 2026.

## What v1 showed

In the 4 failing seeds the skilled miner's EMA skill was at or below 0 at round 500, so it
received no weight and emission went to the owner. The 20 spray hotkeys received 0 weight in
all 20 seeds. The true edge in the simulation is small (expected round score about 0.005)
next to the per-round noise, and an EMA with alpha = 0.05 remembers only about 20 rounds.
The rule failed by paying the honest miner nothing, not by paying the attacker.

## The one change

- EMA alpha goes from 0.05 to 0.01 (about 100 rounds of memory; about 4 days at one round
  per hour). Everything else in v1's scoring rule is unchanged.

The value 0.01 was chosen by looking at seeds 0 to 19 of v1 (alphas 0.02, 0.01 and 0.005 each
held A1 in 19 of 20 of those seeds). Because those seeds were used to choose it, v2 is judged
only on new seeds.

## Experiment A, v2

Identical to v1 (500 rounds, 4 coins, same miners and pass lines A1, A2, A3), except:
- alpha = 0.01;
- seeds 1000 to 1019, never run before this file was committed.

Added pass line:
- A4: the combined share of the 20 spray hotkeys is at most 0.05 in all 20 seeds.

## Unchanged

Experiments B and C are not rerun for v2; they do not depend on alpha.
