# Mechanism

How one herdcast round works and how miners are paid. Attacks and failure handling are in
[THREAT-MODEL.md](THREAT-MODEL.md); measured results are in [RESULTS.md](RESULTS.md).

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

## Scoring rule (v3, live)

- Per coin: s = (0.5 − y)² − (p − y)². That is the coin-flip Brier score minus the miner's.
  The Brier score is strictly proper: a miner maximises its expected score only by reporting
  what it actually believes.
- p is clipped to [0.02, 0.98]; a missing forecast counts as 0.5, so silence scores 0.
- Round score = mean over coins with an outcome.
- Identical vectors (rounded to 0.01) from k hotkeys each get s / k.
- Skill = EMA of round scores with alpha 0.002, divided by 1 − (1 − alpha)^n where n is the
  number of rounds the hotkey has been scored. This is a weighted mean of the hotkey's own
  history with a memory of about 500 rounds (about 21 days at one round an hour).
- Gate: no weight before 72 scored rounds (3 days).
- Weights = max(skill, 0), normalised. If nobody is positive, weight goes to the owner uid,
  which on Bittensor means that emission is not paid to any miner.

History: v1 used alpha 0.05 and v2 alpha 0.01, both without bias correction or gate. Both
failed their main test (results in RESULTS.md). v3 was chosen on development seeds and judged
on new ones.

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

## Roles

| Role | Runs | Signs |
|---|---|---|
| Miner | `herdcast mine --loop` | channel commitment (its own hotkey, paid by its coldkey) |
| Validator | `herdcast validate --loop` | set_weights (commit-reveal on the testnet subnet) |
| Owner | `herdcast deploy`, `activate` | register_network, start_call |
