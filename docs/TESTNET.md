# Testnet

Bittensor public testnet only (`wss://test.finney.opentensor.ai:443`, `--network test`). The
CLI exits on `finney` or any mainnet name. Test TAO has no value; no real TAO is used.

<!--TESTNET-STATE-->
<!--/TESTNET-STATE-->

## Chain facts read before registering (4 December 2026)

| Fact | Value | Read with |
|---|---|---|
| Subnet registration cost (lock) | 1 test TAO | `subnets.subnet_registration_cost()` |
| Network registration rate limit | 720 blocks, network-wide | `SubtensorModule.NetworkRateLimit` |
| Last network registration | block 8,586,026 (so the next one opens at 8,586,746) | `LastRateLimitedBlock[NetworkLastRegistered]` |
| Start-call delay | 0 blocks | `SubtensorModule.StartCallDelay` |
| Commit-reveal weights | on by default for new subnets | `subnets.commit_reveal_enabled(netuid)` |

A first attempt at 3:10 PM IST was refused with "per-key rate limit ... network registration"
because another subnet had been registered 217 blocks earlier. It cost nothing. The record is
in `docs/data/testnet-deploy.json`.

## What you need

- Python 3.10+, this repository, `pip install -e .[test]`.
- A wallet created for testnet only, kept outside the repository:
  one coldkey (`herdcast`) and three hotkeys (`owner`, `miner-momentum`, `miner-herd`).
- About 5 test TAO on the coldkey: 1 for the lock, the registration burn for each miner
  hotkey, and fees. Sources: https://taoswap.org/testnet-faucet (1 test TAO per claim,
  captcha) or the testnet TAO request channel on the Bittensor Discord.

## Step by step (PowerShell; Linux and macOS use `export NAME=value`)

```powershell
# 0. point both tools at a wallet folder outside the repo
$env:HERDCAST_WALLET_PATH = "C:\keys\bittensor-wallets"
$env:BT_WALLET_PATH       = $env:HERDCAST_WALLET_PATH

# 1. create the wallet once. btcli asks for a coldkey password and prints each mnemonic
#    once: write them down offline, never into a chat, email or repository
btcli wallet create -w herdcast -H owner
btcli wallet new-hotkey -w herdcast -H miner-momentum
btcli wallet new-hotkey -w herdcast -H miner-herd
$env:BT_WALLET_PASSWORD = "<the coldkey password>"   # for unattended signing; this terminal only

# 2. dry run: balance, lock cost and fee; nothing is sent
herdcast deploy --network test

# 3. register the subnet (prints the netuid and writes docs/data/testnet-deploy.json)
herdcast deploy --network test --execute
$env:NETUID = "<netuid printed above>"

# 4. activate it, then register the two miners (each pays the subnet's burn)
herdcast activate --network test --netuid $env:NETUID --execute
herdcast register --network test --netuid $env:NETUID --hotkey miner-momentum --execute
herdcast register --network test --netuid $env:NETUID --hotkey miner-herd --execute

# 5. check: hotkeys, commit-reveal flag, burn
herdcast status --network test --netuid $env:NETUID

# 6. run, each in its own terminal (they keep going until stopped)
herdcast mine --network test --netuid $env:NETUID --hotkey miner-momentum --kind momentum --loop
herdcast mine --network test --netuid $env:NETUID --hotkey miner-herd --kind herd --herd path\to\history.json --loop
herdcast validate --network test --netuid $env:NETUID --loop
```

Miners submit 120 seconds before each hour (UTC). The validator records the chain head at
each hour, opens the forecasts with drand, scores them after the next hourly close, sets
weights and appends one line per round to `docs/data/testnet-rounds.jsonl`
([format](ROUND-LOG.md)). Steps 3 to 5 are also in `scripts/testnet-bringup.sh` (dry run
unless `EXECUTE=1`).

## Not yet verified on testnet

Anything not listed under "State" above has not run against the live subnet yet.
