# herdcast — pitch

## Problem

Crypto signal sellers publish track records they can edit, delete or backfill. Buyers cannot
tell a calibrated forecaster from a lucky one or a copier.

## Product

A Bittensor subnet that produces hourly direction probabilities for BTC, ETH, SOL and HYPE,
where every forecast is sealed before its hour and scored after it with one public, proper
rule. The track record cannot be edited, and a forecast cannot be copied while it still
counts.

## Customers

- Trading desks and bot builders who want a calibrated probability feed with a verifiable
  record, not a black-box signal.
- Signal marketplaces that need an honest leaderboard.
- Researchers who want a public benchmark for short-horizon forecasting.

## Revenue beyond emissions

Read access to the live forecast stream (aggregated and per miner) and to historical,
scored rounds, sold by subscription. Emissions bootstrap miners; paid reads are meant to
sustain them.

## What is proven today

- The round runs end to end on a local chain with real drand sealing and real Hyperliquid
  prices; late copies, early-reveal seals and stale forecasts are rejected.
- In simulation, the rule pays random spraying nothing (0 share in all 20 seeds) and
  cloning gains nothing.
- Open problem, stated plainly: the rule does not yet reliably pay a small honest edge
  within 500 rounds (A1 failed in v1 and v2).
- The reference miners have no edge out of sample (p = 0.158). They are baselines.

## Go to market

1. Testnet subnet with public round logs (checkpoint 2).
2. Invite forecasters from the Hyperliquid trading community; publish a weekly scored
   leaderboard.
3. Paid read API after a month of clean rounds; mainnet only after that.
