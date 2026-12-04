# herdcast — pitch

**One line.** A forecast you cannot copy, edit or backdate: hourly crypto direction
probabilities, sealed on-chain before the hour and scored in public after it.

## Problem

Crypto signal sellers show track records they can edit, delete or backfill. Buyers cannot tell
a calibrated forecaster from a lucky one, or from someone copying a better forecaster a minute
later. Paid leaderboards have the same flaw: whoever runs the board can see every entry.

## Product

A Bittensor subnet. Every hour each miner commits the probability that BTC, ETH, SOL and HYPE
close higher one hour later. The commitment is drand-timelocked to the start of the hour, so
no one, validators included, can read it until it no longer counts. Validators score it with
the Brier score against public Hyperliquid candles. The output is a forecast stream with a
track record fixed on-chain at the moment each forecast was made.

## Why a subnet, not a website

- The seal and the cutoff are enforced by the chain and drand, not by a trusted operator.
- Yuma consensus pays the miners whose probabilities are best calibrated, with no judge.
- Validators commit their weights timelocked too, so they cannot copy each other.

## Customers

- Trading desks and bot builders who want a calibrated probability feed with a verifiable
  record, not a black-box signal.
- Signal marketplaces that need a leaderboard nobody can game by watching other entries.
- Researchers who want a public benchmark for short-horizon forecasting.

## Revenue beyond emissions

Subscription reads of the live aggregated stream and of per-miner scored histories.
Emissions bootstrap the miners; paid reads are meant to sustain them.

## Evidence today (4 December 2026)

- Preregistered simulation, 20 unseen seeds: the v3 rule paid a skilled miner over 20 spray
  hotkeys in 20 of 20, paid spraying, cloning and lagged copying nothing (20 of 20 each).
- Two earlier rules failed the same test (16 of 20, 17 of 20) and v3 fails another one: a
  skilled miner joining halfway was paid in only 17 of 20 (needed 18). Published, not hidden.
- Real-data backtest: the momentum reference miner has no edge out of sample (p = 0.158).
  It is a baseline, and the subnet does not depend on it.
- Local chain: late copies were rejected in every round.

## Go to market

1. Testnet subnet with a public round log (checkpoint 2, 22 December 2026).
2. Invite forecasters from the Hyperliquid trading community; publish a weekly leaderboard.
3. Paid read API after a month of clean rounds. Mainnet only after that.
