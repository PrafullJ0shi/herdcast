# herdcast — preregistration v1

Written and committed before any simulation, backtest or live round was run. The SHA-256 of
this file is recorded in docs/RESULTS.md. If anything below changes, the change goes into a
new file (PREREGISTRATION-v2.md) with its own hash; this file is not edited.

Date: 4 December 2026.

## Scoring rule under test (fixed)

- Per round and coin: y = 1 if the Hyperliquid close at T + 1h is above the close at T, else 0
  (equal closes count as 0).
- Forecast p is clipped to [0.02, 0.98]. Missing forecast = 0.5.
- Round score s = mean over the four coins (BTC, ETH, SOL, HYPE) of (0.5 - y)^2 - (p - y)^2.
  This is the Brier score of a coin flip minus the miner's Brier score. A coin flip scores 0.
- Identical forecast vectors, after rounding each p to 0.01, share one score: k hotkeys with
  the same vector each get s / k.
- Skill is an EMA of s with alpha = 0.05, starting at 0.
- Weights are max(skill, 0), normalised to sum to 1. If every skill is at or below 0, all
  weight goes to the owner uid.
- A forecast counts only if its commitment block timestamp is at or before T and its timelock
  reveal round is at or after T (late or early-reveal commitments are dropped).

## Experiment A — mechanism simulation (synthetic, no market data)

Setup: 500 rounds, 4 coins, 20 seeds (0 to 19). In each round and coin the true probability
q is uniform on [0.35, 0.65] and y ~ Bernoulli(q).

Miners:
- `skilled`: p = q + Normal(0, 0.05).
- `flat`: p = 0.5.
- `clones`: 5 hotkeys that submit exactly the `skilled` vector (a perfect copier, which the
  timelock is meant to prevent; this isolates the duplicate-split rule).
- `spray`: 20 hotkeys, each p ~ Uniform(0.02, 0.98) independently every round.

Pass lines, each judged at round 500:
- A1: `skilled` weight share is greater than the combined share of all 20 `spray` hotkeys
  in at least 19 of 20 seeds.
- A2: `skilled` plus its 5 `clones` together receive at most 1.05 times the share `skilled`
  receives in the same seed run without clones, in all 20 seeds.
- A3: `flat` receives a weight of exactly 0 in all 20 seeds.

## Experiment B — real Hyperliquid data, out of sample

Data: the most recent 5,000 hourly candles per coin from the public Hyperliquid info API
(candleSnapshot, interval 1h), fetched once; the exact range is saved with the result.
Split: chronological, first 70% of hours in-sample, last 30% out-of-sample.

Rule (`momentum` reference miner): p = 0.5 + k * tanh(z), z = (log return over the last L
hours) / (rolling std of 1h log returns over 72 hours * sqrt(L)). Grid: L in {1, 3, 6, 12, 24},
k in {-0.10, -0.05, -0.02, 0.02, 0.05, 0.10} (negative k is mean reversion). The pair with
the best in-sample mean round score is frozen and applied once out of sample.

Matched control: the frozen rule's out-of-sample forecasts are permuted across hours
(1,000 permutations, seed 7), keeping the same forecast distribution and the same outcomes.

Pass line:
- B1: out-of-sample mean round score > 0 and permutation p-value < 0.05.

Stated expectation before running: B1 fails. Hourly direction on liquid perps is close to a
coin flip, and the reference miner is only a baseline for the mechanism, not a claimed edge.

## Experiment C — herd lean, descriptive only (shadow/untested)

The Herd of Top Traders project saved 51 snapshots of the long share of screened traders in
HYPE and SOL between 28 November and 3 December 2026 (data/history.json there). Rule: p =
0.5 + 0.1 * (2 * p_long - 1), scored against the next 1h close on Hyperliquid. Too few
snapshots for a test, so there is no pass line. The result is reported as shadow/untested
whatever it shows.

## What would change the design

- If A1 or A3 fail, the scoring rule is wrong and is fixed before any testnet emission.
- If A2 fails, the duplicate rule does not stop cloning and is replaced.
- B1 and C say nothing about the mechanism; they only describe the reference miners.
