# herdcast — design

Written before any code. If the code and this file disagree, this file is updated first.

## What it is

herdcast is a Bittensor subnet for short-horizon crypto direction forecasts. Each round,
miners publish a probability that each of four Hyperliquid perpetuals (BTC, ETH, SOL, HYPE)
closes higher one hour later. Forecasts are sealed on chain with drand timelock encryption
before the round starts, so nobody can read or copy them until the cutoff has passed.
Validators open the sealed forecasts after the cutoff, wait for the hour to close, score each
miner against realised Hyperliquid prices with the Brier score, and set weights from a moving
average of that score.

The commodity is a calibrated, tamper-evident forecast stream with a public track record.
The "herd" in the name is the reference miner's input: what screened, real Hyperliquid
traders hold (from the separate Herd of Top Traders project). That input is labelled
shadow/untested, because no test in that project has shown it predicts price.

Track: 2026 Bittensor Global Hackathon, Track 1 (Build a Subnet). Testnet only.

## Mechanism in one paragraph

Round r opens at hour boundary T_r. A miner's forecast counts only if its sealed commitment
is in a block whose timestamp is at or before T_r and whose drand reveal round is at or after
T_r. The validator scores s = mean over coins of [(0.5 - y)^2 - (p - y)^2], where p is the
forecast (clipped to [0.02, 0.98]) and y is 1 if the close at T_r + 1h is above the close at
T_r. A missing forecast scores 0, the same as a coin flip. Identical forecast vectors (rounded
to 0.01) from several hotkeys share one score, divided equally. Each miner's skill is an
exponential moving average with alpha = 0.05 (about 20 rounds of memory). Weights are
max(skill, 0), normalised; when nobody is positive, all weight goes to the owner uid.

## Honesty rules

- PREREGISTRATION.md fixes every hypothesis, metric and pass line before any simulation or
  backtest runs. Its SHA-256 is recorded in docs/RESULTS.md. Changes after that are new
  versions with a new hash, never edits.
- Every figure in README and docs comes from a script in scripts/ and a file in docs/data/.
- Negative results are reported in the same place and the same size as positive ones.
- Untested ideas are labelled shadow/untested.
- Testnet only. Mainnet (finney) is refused in code. No real TAO is spent.
- Keys and mnemonics never enter the repository.
- Built with AI-assisted coding; the README says so.

## Visual style

Technical-report feel: plain paper, ink, hairlines, numbers in tables, figures with captions.

- Paper `#F7F5F0`, ink `#1C1B19`, muted `#5F5B53`, hairline `#D8D3C8`.
- One accent: `#9A3B12` (oxide red). Dark banner companion `#E0895C`, used only on the dark
  banner. The accent marks at most two elements per figure or page section.
- Fonts: Newsreader for titles, IBM Plex Sans for text. IBM Plex Mono (same family) only for
  addresses, hashes, commands and numbers in tables.
- Type scale (px): 12, 14, 16, 20, 28, 40. Spacing scale (px): 4, 8, 12, 16, 24, 32, 48, 64.
- Diagrams: right-angle connectors only, at most 9 nodes, no shadows, no raw Mermaid renders.
- No gradients, glows, emoji, generic card grids or vague taglines.

## Names

- Project: herdcast. Package: `herdcast`. CLI: `herdcast`.
- Reference miners: `flat` (always 0.5), `momentum`, `herd` (shadow/untested).
