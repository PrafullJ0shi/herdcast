# Roadmap

## Now (checkpoint 1, 6 December 2026)

- Proposal, mechanism, preregistered results, local chain demo. Done.
- Testnet subnet: waiting on test TAO.

## Checkpoint 2 (22 December 2026)

- Register the subnet on testnet, record the netuid and the extrinsic.
- Run the reference miners and the validator every hour on testnet for at least a week and
  publish the round log in `docs/data/`.
- Enable commit-reveal weights on the subnet and record the hyperparameter change.
- Verify the commitment read and `set_weights` against the live subnet; fix what differs.

## v3 scoring candidates (shadow/untested, none has been run)

- Pay relative to the field: weight by skill minus the median skill, so a small honest edge
  is paid even when every absolute skill is near 0.
- More outcomes per round (more coins, or several horizons) to cut noise per round.
- A minimum number of scored rounds before any weight, to blunt lucky new hotkeys.

Any of these goes through a new preregistration file before it runs.

## Toward mainnet

- A paid read API for the sealed-then-scored forecast stream and per-miner track records.
- No mainnet step happens inside this hackathon.
