# Changelog

## 0.2.0 — 4 December 2026

- Scoring rule v3: bias-corrected moving average (α 0.002) and a 72-round gate, chosen on
  development seeds 100–299 and preregistered before its run (PREREGISTRATION-v3.md).
- Experiment A v3 on fresh seeds 2000–2019: A1–A5 pass (20 of 20 each); **A6 fails**, 17 of
  20 against 18 needed. Experiment D (descriptive): smallest edge the rule can see.
- New attacks in the simulation: a lagged copier and a late-joining skilled miner.
- Robustness: retries with backoff for chain and drand calls; rounds skipped, not guessed,
  when drand or prices are unavailable; tolerant commitment parsing.
- Weights through the SDK's commit-reveal path; `status` reports the commit-reveal flag.
- `herdcast demo`: one command, three one-minute local rounds, JSONL round log.
- `herdcast validate --loop` and `mine --loop` for hourly testnet rounds.
- Docs split into MECHANISM, THREAT-MODEL, RESULTS, TESTNET, ROUND-LOG, ROADMAP; new
  architecture diagram. 24 tests.
- Testnet: first registration attempt refused by the network-wide rate limit (no cost).

## 0.1.0 — 4 December 2026

- Forecast payload `hc1` and drand timelock sealing.
- Scoring rule: Brier skill against a coin flip, duplicate split, EMA, weights.
- Local chain and testnet adapter; mainnet refused.
- Round logic with cutoff snapshot, late / early-reveal / stale rejection.
- Preregistration v1 and v2; experiments A (simulation), B (out-of-sample backtest),
  C (herd lean, shadow/untested). A1 failed in v1 and in v2; B1 failed.
- Local chain demo with real drand and Hyperliquid prices.
- Testnet wallet and dry-run plan of the subnet registration; not registered yet.
