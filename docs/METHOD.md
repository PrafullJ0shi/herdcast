# Method

## The commodity

A stream of hourly probability forecasts for four liquid Hyperliquid perpetuals (BTC, ETH,
SOL, HYPE), each one sealed before its hour starts and scored after it ends. The output a
buyer gets is not "a signal" but a ranked, public, tamper-evident track record per miner:
who was calibrated, over how many rounds, measured by one fixed proper scoring rule.

## Round timeline

| Time | Who | What |
|---|---|---|
| before T | miner | encodes `hc1|T|p1,p2,p3,p4`, timelock-encrypts it to the drand quicknet round at T, publishes the ciphertext (about 276 bytes) as a channel commitment (mechanism 0, channel 7) |
| T | validator | records the chain head. Commitments in later blocks are dropped |
| T + a few s | validator | drand publishes round T; the validator decrypts every on-time commitment |
| T + 1h | validator | reads the Hyperliquid 1h candles, sets y = 1 per coin if the close rose |
| T + 1h | validator | scores, updates the EMA, sets weights |

## Scoring rule (v2)

- Per coin: s = (0.5 − y)² − (p − y)². That is the coin-flip Brier score minus the miner's.
  The Brier score is strictly proper: a miner maximises its expected score only by reporting
  what it actually believes.
- p is clipped to [0.02, 0.98]; a missing forecast counts as 0.5, so silence scores 0.
- Round score = mean over coins with an outcome.
- Identical vectors (rounded to 0.01) from k hotkeys each get s / k.
- Skill = EMA of round scores with alpha 0.01.
- Weights = max(skill, 0), normalised. If nobody is positive, weight goes to the owner uid,
  which on Bittensor means that emission is not paid to any miner.

## Attacks and what stops them

| Attack | Defence | Evidence |
|---|---|---|
| Copy a good miner's forecast | Sealed until T; after T a new commitment is late | tests/test_rounds.py; local demo, `late-copier` rejected |
| Seal to an earlier drand round so others can read it early | Rejected unless the reveal time is at or after T | tests/test_rounds.py |
| Reuse an old forecast | Round id must equal T | tests/test_rounds.py |
| Register many hotkeys with the same vector | Duplicates split one score | Experiment A2, local demo twin |
| Spray many random hotkeys and hope one gets lucky | Proper score is negative on average for random p; EMA over ~100 rounds; registration burn per hotkey | Experiment A4: spray share 0 in all seeds |
| Validators copying each other's weights | Bittensor commit-reveal weights (hyperparameter), to be enabled on the testnet subnet | not yet tested |
| A flat 0.5 forecaster farming emission | Scores exactly 0, so weight 0 | Experiment A3 |

## Known weakness

The rule does not reliably pay a small real edge within 500 rounds (Experiment A1 fails in
v1 and v2). With binary outcomes the noise per round is large next to any realistic edge.
Candidates for v3 are listed in ROADMAP.md as shadow/untested; none has been run.

## Why Bittensor

A forecast track record is only worth something if nobody could edit it after the fact and
nobody could copy it before the fact. The chain gives the first (block-ordered commitments),
drand gives the second (no one can open a sealed forecast early, including the author), and
Yuma consensus pays whoever keeps being right without a central party choosing winners.

## Data sources

- Hyperliquid public info API, `candleSnapshot`, no key.
- drand quicknet public beacon (through `bittensor.timelock`).
- Herd lean: the long share of screened Hyperliquid traders from the separate Herd of Top
  Traders project, which collected 1,871,953 addresses and screened 1,906 of them as real
  traders (806 strict, 1,100 probable) as of 4 December 2026. Used only by the shadow miner.
