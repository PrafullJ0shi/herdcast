# Roadmap

## Checkpoint 1 (6 December 2026)

- Proposal, mechanism, threat model, three preregistered rule versions with results, local
  chain demo, round-log format. Done.
- Testnet subnet registered: **netuid 670**, block 8,586,747, extrinsic `8586747-0006`; activated;
  both reference miners registered; six scored 5-minute rounds. Done ([RESULTS](RESULTS.md#testnet)).
- Hourly rounds run on the UTC hour (half past the hour in IST) from 17:30 IST on 4 December; the first scores at 18:30 IST.

## Checkpoint 2 (22 December 2026)

- Keep the hourly rounds on netuid 670 running for at least a week, with the round log published
  in `docs/data/testnet-rounds.jsonl`.
- The subnet allows one weights update per 100 blocks (about 20 minutes): keep rounds at one hour.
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
