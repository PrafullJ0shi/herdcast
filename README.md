<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.png">
    <img alt="herdcast: a Bittensor testnet subnet for sealed crypto direction forecasts" src="docs/assets/banner-light.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-9A3B12"></a>
  <img alt="bittensor SDK 11.3.8" src="https://img.shields.io/badge/bittensor%20SDK-11.3.8-5F5B53">
  <img alt="Tests: 18 passed" src="https://img.shields.io/badge/tests-18%20passed-5F5B53">
  <a href="docs/RESULTS.md"><img alt="Preregistered: v1 and v2" src="https://img.shields.io/badge/preregistered-v1%20%2B%20v2-5F5B53"></a>
  <a href="docs/TESTNET.md"><img alt="Testnet: not registered yet" src="https://img.shields.io/badge/testnet-not%20registered%20yet-5F5B53"></a>
</p>

# herdcast: a Bittensor subnet where miners publish sealed hourly crypto forecasts and validators score them against Hyperliquid prices

**herdcast** is a [Bittensor](https://bittensor.com) subnet (Track 1, Build a Subnet, 2026
Bittensor Global Hackathon). Each hour, miners publish the probability that BTC, ETH, SOL and
HYPE close higher one hour later. Each forecast is encrypted with
[drand](https://drand.love) timelock to the start of the hour and stored as an on-chain
commitment, so nobody can read or copy it while it still counts. After the hour, validators
open the forecasts, score them with the Brier score against public
[Hyperliquid](https://hyperliquid.xyz) prices, and set weights from a moving average.

The commodity is a calibrated forecast stream with a track record nobody can edit. Python,
the official bittensor SDK, no API keys.

**Live page:** [prafullj0shi.github.io/herdcast](https://prafullj0shi.github.io/herdcast/) ·
**Pitch:** [docs/PITCH.md](docs/PITCH.md) · **Results:** [docs/RESULTS.md](docs/RESULTS.md)

![One herdcast round: miner, chain commitment, validator, weights; drand and Hyperliquid feed the validator](docs/assets/mechanism.png)

## Status

Version 0.1.0, 4 December 2026. What is true today:

- `pytest` reports **18 passed, 0 failed**.
- Full rounds ran on a local chain with real drand sealing and real Hyperliquid prices
  ([results](docs/RESULTS.md#local-chain-demo-real-drand-real-prices)). A copy submitted
  after the cutoff was rejected.
- **Not on testnet yet.** The testnet wallet exists and the subnet registration was planned
  against the live chain (lock cost 1 test TAO, fee 0.0017), but the coldkey holds 0 test
  TAO. There is no netuid yet ([docs/TESTNET.md](docs/TESTNET.md)).

## Results, including the ones that failed

Every claim was preregistered and hash-locked before it ran
([PREREGISTRATION.md](PREREGISTRATION.md), [PREREGISTRATION-v2.md](PREREGISTRATION-v2.md)).

| Test | Result |
|---|---|
| A2: five clones of a good miner gain nothing | pass, 20 of 20 seeds |
| A3: a flat 0.5 forecaster earns nothing | pass, 20 of 20 seeds |
| A4: 20 random spray hotkeys get at most 5% combined | pass, 20 of 20 seeds (share 0 in every seed) |
| A1: a skilled miner out-earns the sprayers | **fail**: 16 of 20 (v1), 17 of 20 on fresh seeds (v2); needed 19 |
| B1: the momentum reference miner beats a coin flip out of sample | **fail**: score −0.000336, permutation p 0.158, 1,471 hours |
| C: herd lean of screened traders | shadow/untested: 60 hours scored, below 0 on both coins |

A1 fails because the rule sometimes pays nobody: with binary outcomes, 500 rounds are not
always enough to tell a small real edge from zero. It never paid the attacker. Next steps
are in [docs/ROADMAP.md](docs/ROADMAP.md).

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
herdcast sim
```

On macOS and Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

## Usage

```powershell
herdcast sim                    # experiment A, writes docs/data/experiment-a-v2.json
herdcast backtest               # experiment B on 5,000 Hyperliquid hours
herdcast demo --rounds 2        # local chain, real drand, real prices, 5-minute rounds
herdcast deploy --network test  # testnet dry run: balance, lock cost, fee
python scripts/write_results.py # regenerate docs/RESULTS.md from docs/data
```

Testnet bring-up, mining and validating: [docs/TESTNET.md](docs/TESTNET.md).

## How it works

- **Miner** encodes `hc1|T|p_btc,p_eth,p_sol,p_hype`, seals it to the drand round at the
  cutoff T and publishes it as a channel commitment (mechanism 0, channel 7, 276 bytes).
- **Validator** records the chain head at T and drops later commitments, rejects seals that
  open before T and forecasts for another round, opens the rest, and waits for the hour.
- **Score**: per coin (0.5 − y)² − (p − y)², the coin-flip Brier score minus the miner's.
  Identical vectors share one score. Skill is an EMA (alpha 0.01). Weights are
  max(skill, 0), normalised; if nobody is positive, weight goes to the owner uid.

Details and the attack table: [docs/METHOD.md](docs/METHOD.md).

## Project structure

```text
src/herdcast/protocol.py   payload format, drand seal and open
src/herdcast/scoring.py    Brier skill, duplicate split, EMA, weights
src/herdcast/rounds.py     one round: commit, cutoff, collect, score, set weights
src/herdcast/chain.py      local chain and bittensor testnet adapter (mainnet refused)
src/herdcast/market.py     Hyperliquid candles and outcomes
src/herdcast/miners.py     reference miners: flat, momentum, herd (shadow/untested)
src/herdcast/sim.py        experiment A
src/herdcast/backtest.py   experiments B and C
scripts/                   results writer, testnet bring-up
docs/                      method, results, testnet, pitch, roadmap, data, live page
tests/                     pytest suite
```

## Documentation

[Method](docs/METHOD.md) · [Results](docs/RESULTS.md) · [Testnet](docs/TESTNET.md) ·
[Pitch](docs/PITCH.md) · [Roadmap](docs/ROADMAP.md) · [Changelog](CHANGELOG.md) ·
[Design notes](DESIGN.md)

## Roadmap

- Register the subnet on testnet and run hourly rounds for at least a week (checkpoint 2).
- Enable commit-reveal weights and verify the commitment read against the live subnet.
- A v3 scoring rule that pays a small honest edge, preregistered before it runs.

## Limits

- No testnet netuid yet; all round evidence so far is from the local chain.
- The reference miners have no edge. They exist to exercise the mechanism.
- The herd miner uses a long-share feed from a separate project and is untested.

## Disclosure

New project, started 4 December 2026 for this hackathon. It reuses one idea and one data feed
from earlier work by the same author: the screened-trader long share from Herd of Top
Traders. Built with AI-assisted coding; every figure comes from a script in this repository.

## Licence

MIT.
