<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.png">
    <img alt="herdcast: a Bittensor testnet subnet for sealed crypto direction forecasts" src="docs/assets/banner-light.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-9A3B12"></a>
  <img alt="bittensor SDK 11.3.8" src="https://img.shields.io/badge/bittensor%20SDK-11.3.8-5F5B53">
  <img alt="Tests: 24 passed" src="https://img.shields.io/badge/tests-24%20passed-5F5B53">
  <a href="docs/RESULTS.md"><img alt="Preregistered: v1, v2, v3" src="https://img.shields.io/badge/preregistered-v1%20%C2%B7%20v2%20%C2%B7%20v3-5F5B53"></a>
  <!--BADGE-TESTNET--><a href="docs/RESULTS.md#testnet"><img alt="Testnet: netuid 670" src="https://img.shields.io/badge/testnet-netuid%20670-9A3B12"></a><!--/BADGE-TESTNET-->
</p>

# herdcast: a Bittensor subnet for sealed hourly crypto forecasts, scored against public prices

Each hour, herdcast miners publish the probability that BTC, ETH, SOL and HYPE close higher one
hour later. A forecast is encrypted with [drand](https://drand.love) timelock to the start of the
hour and stored as an on-chain commitment, so nobody can read or copy it while it still counts.
After the hour, validators open every forecast, score it with the Brier score against public
[Hyperliquid](https://hyperliquid.xyz) candles and set weights. The commodity is a calibrated
forecast stream whose track record nobody can edit afterwards.

Track 1 (Build a Subnet), 2026 Bittensor Global Hackathon. Python, the official bittensor SDK,
no API keys, testnet only.

**Live page:** [prafullj0shi.github.io/herdcast](https://prafullj0shi.github.io/herdcast/) ·
**Pitch:** [docs/PITCH.md](docs/PITCH.md) · **Results:** [docs/RESULTS.md](docs/RESULTS.md)

![Architecture: miners write sealed commitments on the Bittensor testnet; the validator reads them at the cutoff, opens them with drand, scores them with Hyperliquid prices and sets weights; Yuma consensus pays emission](docs/assets/architecture.png)

## Status

Version 0.2.0, 4 December 2026.

<!--STATUS-TESTNET-->
- **Testnet: subnet 670**, registered 4 December 2026, 16:50 IST (block 8,586,747, extrinsic
  `8586747-0006`, [explorer](https://polkadot.js.org/apps/?rpc=wss%3A%2F%2Ftest.finney.opentensor.ai%3A443#/explorer/query/0xbc5382e3935064f6355ccb1f2968f947ec304127860a63e96f51a66e3801665e)).
  Activated, commit-reveal on, both reference miners registered (burns τ0.97 and τ1.21),
  6 five-minute rounds scored on chain (12 sealed commitments, 6 of 6 opened with drand,
  1 weights commit; the rest hit the 100-block weights limit). Hourly rounds running. Evidence: [RESULTS](docs/RESULTS.md#testnet).
<!--/STATUS-TESTNET-->
- `pytest`: **24 passed, 0 failed**.
- Local chain: 3 rounds with real drand sealing and real Hyperliquid prices. A copy committed
  one block after each cutoff was rejected all 3 times ([round log](docs/data/local-rounds.jsonl)).

## Results, including the ones that failed

Every pass line was hash-locked in a preregistration file before its run
([v1](PREREGISTRATION.md), [v2](PREREGISTRATION-v2.md), [v3](PREREGISTRATION-v3.md)). Each
version ran on 20 seeds it had never seen; v3's setting was chosen on separate development seeds.

| Test (500 simulated rounds, 20 seeds) | v1 α 0.05 | v2 α 0.01 | v3 α 0.002 + 72-round gate |
|---|---|---|---|
| A1: a skilled miner out-earns 20 spray hotkeys (need ≥19) | **fail** 16/20 | **fail** 17/20 | pass 20/20 |
| A2: five clones of the skilled miner gain nothing | pass 20/20 | pass 20/20 | pass 20/20 |
| A3: a flat 0.5 forecaster earns nothing | pass 20/20 | pass 20/20 | pass 20/20 |
| A4: spray hotkeys get ≤5% combined | 20/20 (not preregistered) | pass 20/20 | pass 20/20 |
| A5: a miner copying last round's forecasts gets ≤5% | — | — | pass 20/20 |
| A6: a skilled miner joining at round 250 is paid by round 500 (need ≥18) | — | — | **fail** 17/20 |

| Test on real Hyperliquid data | Result |
|---|---|
| B1: the momentum reference miner beats a coin flip out of sample | **fail**: score −0.000336 over 1,471 hours, permutation p 0.158 |
| C: herd lean of screened traders | shadow/untested: 60 hours, below 0 on both coins |
| D: smallest edge v3 can see (descriptive) | paid in 20/20 seeds at edge +0.0026; 7/20 at edge −0.0006 |

v1 and v2 failed because a short moving average sometimes sat at or below 0 for an honest
miner, so nobody was paid. v3 fixed that with a longer memory and a gate, and the same longer
memory made a late joiner slow to be paid (A6). Both failures stay in the record; the roadmap
says what comes next. Full tables: [docs/RESULTS.md](docs/RESULTS.md).

## Quick start (Windows)

You need [Python 3.10+](https://www.python.org/downloads/) and [Git](https://git-scm.com).
In PowerShell:

```powershell
git clone https://github.com/PrafullJ0shi/herdcast
cd herdcast
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .[test]
pytest -q
herdcast demo
```

`herdcast demo` runs three one-minute rounds on a local chain with real drand and real
Hyperliquid prices, about four minutes, and prints each round's log line.

On macOS and Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

## Usage

```powershell
herdcast demo                   # local chain, real drand, real prices: 3 one-minute rounds
herdcast sim                    # experiment A with the v3 rule (--prereg v1|v2 for the old ones)
herdcast backtest               # experiments B and C on 5,000 Hyperliquid hours
herdcast deploy --network test  # testnet dry run: balance, lock cost, fee
python scripts/write_results.py # regenerate docs/RESULTS.md from docs/data
```

The demo writes one JSON line per round in the [round-log format](docs/ROUND-LOG.md).
Testnet registration, mining and validating: [docs/TESTNET.md](docs/TESTNET.md).

## How it works

![One round: the miner seals before T, the validator snapshots at T, opens at T, scores at T+1h](docs/assets/mechanism.png)

- **Miner** encodes `hc1|T|p_btc,p_eth,p_sol,p_hype`, seals it to the drand round at the
  cutoff T and publishes it as a channel commitment (mechanism 0, channel 7, 280 bytes).
- **Validator** records the chain head at T and drops later commitments, rejects seals that
  open before T and forecasts for another round, opens the rest with drand (with retries; a
  round is skipped, not guessed, if drand stays down) and waits for the hour to close.
- **Score:** per coin (0.5 − y)² − (p − y)², the coin-flip Brier score minus the miner's.
  Identical vectors share one score. Skill is a bias-corrected moving average (α 0.002); a
  hotkey needs 72 scored rounds before it can earn. Weights are max(skill, 0), normalised;
  if nobody qualifies, weight goes to the owner uid.
- **Weights** are set through the SDK, which sends them as a timelocked commit because the
  subnet has commit-reveal enabled, so validators cannot copy each other either.

Mechanism: [docs/MECHANISM.md](docs/MECHANISM.md). Attacks and known weaknesses:
[docs/THREAT-MODEL.md](docs/THREAT-MODEL.md).

## Project structure

```text
src/herdcast/protocol.py   payload format, drand seal and open
src/herdcast/scoring.py    Brier skill, duplicate split, moving average, gate, weights
src/herdcast/rounds.py     one round: commit, cutoff, collect, score, set weights
src/herdcast/chain.py      local chain and bittensor testnet adapter (mainnet refused)
src/herdcast/market.py     Hyperliquid candles and outcomes
src/herdcast/miners.py     reference miners: flat, momentum, herd (shadow/untested)
src/herdcast/retry.py      retries with backoff for chain and drand calls
src/herdcast/sim.py        experiments A and D
src/herdcast/backtest.py   experiments B and C
scripts/                   results writer, testnet bring-up
docs/                      mechanism, threat model, results, testnet, round log, roadmap, live page
tests/                     pytest suite
```

## Documentation

[Mechanism](docs/MECHANISM.md) · [Threat model](docs/THREAT-MODEL.md) ·
[Results](docs/RESULTS.md) · [Testnet](docs/TESTNET.md) · [Round log](docs/ROUND-LOG.md) ·
[Roadmap](docs/ROADMAP.md) · [Pitch](docs/PITCH.md) · [Changelog](CHANGELOG.md) ·
[Design notes](DESIGN.md)

## Limits

- The reference miners have no edge (B1 failed). They exist to exercise the mechanism.
- No hotkey can earn before 72 scored rounds, so for the first three days of a subnet every
  weight goes to the owner uid.
- The copy and sybil results come from a simulation with independent hourly outcomes; real
  prices are correlated across coins and hours.
- The herd miner uses a long-share feed from a separate project and is untested.

## Disclosure

New project, started 4 December 2026 for this hackathon. It reuses one idea and one data feed
from earlier work by the same author: the screened-trader long share from Herd of Top
Traders. Built with AI-assisted coding; every figure comes from a script in this repository.

## Licence

MIT.
