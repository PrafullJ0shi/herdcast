# Round log format

Every round the validator handles, scored or skipped, is appended as one JSON object per line
(JSON Lines). Testnet: `docs/data/testnet-rounds.jsonl`. Local demo: `docs/data/local-rounds.jsonl`.

| Field | Type | Meaning |
|---|---|---|
| `v` | int | Log format version, currently 1 |
| `network` | string | `local` or `test` |
| `netuid` | int | Subnet id |
| `round` | int | Cutoff T, unix seconds; also the round id inside each forecast |
| `cutoff_utc`, `cutoff_ist` | string | T in UTC (ISO 8601) and in IST |
| `horizon_s` | int | Seconds from T to the outcome close (3600 on testnet) |
| `cutoff_block` | int | Chain head the validator recorded at T; later commitments are late |
| `status` | string | `scored`, `skipped: drand (...)` or `skipped: no outcomes` |
| `outcomes` | object | Coin → 1 (close rose), 0 (did not), or null (no candle) |
| `accepted` | object | Hotkey → [p_btc, p_eth, p_sol, p_hype] |
| `rejected` | object | Hotkey → reason (`late`, `sealed to reveal before the cutoff`, `stale`, `unreadable`) |
| `scores` | object | Hotkey → round score after the duplicate split (silent hotkeys score 0) |
| `estimate` | object | Hotkey → bias-corrected skill after this round |
| `weights` | object | `set`: hotkey → weight; `result`: the chain's answer to set_weights |

A skipped round changes nobody's score. The ledger behind `estimate` is kept in
`runs/testnet-ledger.json` (not committed). Losing it resets every estimate to zero history, so back it up with the log.

Example line (local demo):

```json
{
 "v": 1,
 "network": "local",
 "netuid": 1,
 "round": 1796377920,
 "cutoff_utc": "2026-12-04T09:52:00+00:00",
 "cutoff_ist": "04 Dec 2026, 15:22 IST",
 "horizon_s": 60,
 "cutoff_block": 26,
 "status": "scored",
 "outcomes": {
  "BTC": 1,
  "ETH": 1,
  "SOL": 1,
  "HYPE": 1
 },
 "accepted": {
  "flat": [
   0.5,
   0.5,
   0.5,
   0.5
  ],
  "momentum": [
   0.53,
   0.52,
   0.54,
   0.54
  ],
  "herd": [
   0.5,
   0.5,
   0.6,
   0.41
  ],
  "momentum-twin": [
   0.53,
   0.52,
   0.54,
   0.54
  ]
 },
 "rejected": {
  "late-copier": "late: block 27 after cutoff block 26"
 },
 "scores": {
  "flat": 0.0,
  "momentum": 0.015687500000000014,
  "herd": -0.0020250000000000268,
  "momentum-twin": 0.015687500000000014,
  "late-copier": 0.0
 },
 "estimate": {
  "flat": 0.0,
  "momentum": 0.01764009739131949,
  "herd": -0.0036916644399940892,
  "momentum-twin": 0.01764009739131949,
  "late-copier": 0.0
 },
 "weights": {
  "set": {
   "owner": 1.0,
   "flat": 0.0,
   "momentum": 0.0,
   "herd": 0.0,
   "momentum-twin": 0.0,
   "late-copier": 0.0
  },
  "result": {
   "block": 32,
   "uids": [
    0,
    1,
    2,
    3,
    4,
    5
   ],
   "weights": [
    1.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0
   ]
  }
 }
}
```

In this demo round `momentum` and `momentum-twin` sent the same vector, so each got half of the
round score. `late-copier` committed one block after the cutoff and was rejected. Every weight
stayed with the owner because no hotkey had 72 rounds yet.
