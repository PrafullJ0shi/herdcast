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

## Copying

| Route | What stops it | Evidence |
|---|---|---|
| Read a forecast before the cutoff | It is timelock-encrypted to the drand round at T. Nobody holds a key; the beacon publishes the round signature at T | drand quicknet, `bittensor.timelock` |
| Read it, then submit after the cutoff | The validator records the chain head at T; any commitment in a later block is rejected | tests; local demo `late-copier` rejected in every round |
| Seal to an earlier drand round so a partner can read it early | Rejected unless the ciphertext's reveal time is at or after T | tests/test_rounds.py |
| Resubmit an old forecast | The round id inside the payload must equal T | tests/test_rounds.py |
| Copy the previous round's public forecasts | Allowed by the protocol. It only pays if forecasts persist from hour to hour | A5: lagged copier got at most 5% in all 20 seeds; the simulation has no persistence, so this is weak evidence |
| Validators copying each other's weights | Commit-reveal weights, on by default for new subnets; weights stay hidden for one tempo. The SDK's set_weights switches to a timelocked commit on its own | to be read back from the testnet subnet |

## Sybil and spam

| Route | What stops it | Evidence |
|---|---|---|
| Many hotkeys with the same vector | One score, split k ways | A2 pass in v1, v2, v3 |
| Many hotkeys with random vectors, hoping one is lucky | Random p scores about −0.08 per coin on average; the estimate averages ~500 rounds; 72-round gate; each hotkey pays the subnet's registration burn | A4: 0% weight to 20 spray hotkeys in every seed of every version |
| A coin-flip forecaster farming emission | Scores exactly 0, weight 0 | A3 pass in v1, v2, v3 |
| A new hotkey with a lucky first few rounds | 72-round gate, then a mean over its own history | gate tested in tests/test_robustness.py |
| Registering many miners to crowd out others | Registration burn per hotkey, set by the chain | not tested |

## Known weaknesses

- A6 failed: a skilled miner that joins halfway (250 rounds of history) was paid in 17 of
  20 seeds; the bar was 18. The long memory that fixed A1 makes newcomers slower to earn.
- In the edge sweep, a miner slightly worse than a coin flip (expected round score −0.0006)
  still out-earned the sprayers in 7 of 20 seeds, because 500 rounds cannot always tell
  −0.0006 from 0. The sprayers still got nothing.
- The memory of about 500 rounds reacts slowly when a miner gets worse.
- All anti-copy evidence for lagged copying comes from a simulation without persistence.

## Failure handling

| Failure | What the validator does |
|---|---|
| Chain RPC error | Retries every read, commit and set_weights with backoff (2, 4, 8 s) |
| drand beacon unreachable at T | Retries opening; if it stays down, the round is logged as `skipped: drand` and nobody's score moves |
| Hyperliquid candles missing | Coins without a candle are left out of the round score; if none has one, `skipped: no outcomes` |
| A miner loop hits an error | Logs the error for that round and continues with the next one |

Every round, scored or skipped, goes to the round log ([ROUND-LOG.md](ROUND-LOG.md)).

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
