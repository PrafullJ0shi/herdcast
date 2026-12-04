#!/usr/bin/env bash
# Bring herdcast up on the Bittensor TESTNET once the coldkey holds about 5 test TAO.
# Every step is a dry run unless EXECUTE=1. Mainnet is refused by the CLI.
# Needs: HERDCAST_WALLET_PATH (wallet dir outside the repo), BT_WALLET_PASSWORD.
set -euo pipefail
X=${EXECUTE:+--execute}
herdcast deploy --network test $X                       # register_network (lock cost read live)
NETUID=${NETUID:?set NETUID to the netuid printed by deploy}
herdcast activate --network test --netuid "$NETUID" $X  # start_call, after the chain's delay
for hk in miner-momentum miner-herd; do
  herdcast register --network test --netuid "$NETUID" --hotkey "$hk" $X
done
herdcast status --network test --netuid "$NETUID"
