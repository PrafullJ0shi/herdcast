# Roadmap

## Checkpoint 1 (6 December 2026)

- Proposal, mechanism, threat model, three preregistered rule versions with results, local
  chain demo, round-log format. Done.
- Testnet subnet registered and reference miners running. See [TESTNET.md](TESTNET.md).

## Checkpoint 2 (22 December 2026)

- Hourly testnet rounds for at least a week, with the round log published in `docs/data/`.
- Verify commitment reads and timelocked weight commits on every round; fix what differs.
- Run past the 72-round gate on testnet, so the first real miner weights are set.
- Address A6 (late joiners are slow to be paid). Candidates, all **shadow/untested**:
  - pay relative to the field (skill minus the median skill);
  - more outcomes per round (more coins or horizons) to cut noise per round;
  - a faster average for young hotkeys that hands over to the slow one.
  Any change goes through a new preregistration file, chosen on development seeds only.

## After the hackathon

- Outside forecasters on testnet; a weekly public leaderboard.
- A paid read API for the live stream and per-miner scored histories.
- Mainnet only after a month of clean testnet rounds. No mainnet step happens in this hackathon.
