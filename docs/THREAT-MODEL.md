# Threat model

What a miner or validator could try, what stops it, and the evidence. Where the evidence is
weak or missing, the table says so.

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
