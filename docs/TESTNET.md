# Testnet

Bittensor public testnet only (`wss://test.finney.opentensor.ai:443`). The CLI refuses
`finney` and any mainnet name. No real TAO is used.

## State on 4 December 2026

- Wallet created on the build machine for testnet only. Keys live outside the repository.
  - coldkey `5GHtYKA11u2WNZz8qAaybRTyHkRqpPDCiwjMspiGGy2QXo9M`
  - hotkeys: owner `5HmXg3U48sBmiCgCui5Kq62cmeEnxWBcy5PtBA7mNcAvuM3p`,
    miner-momentum `5ExjHWKvgPcDUT9e7uQKNMuqe72H38c4H9A98u2ZpSjVn4DM`,
    miner-herd `5E4YFgNu7kiMJn9E1nPkXtn8yjdBozunMrBxqf92msoQuqdN`
- Subnet registration cost read from the chain: 1 test TAO. Planned fee 0.0017 test TAO
  (`docs/data/testnet-precheck.json`).
- Balance: 0 test TAO. **No subnet is registered yet, so there is no netuid yet.**

## Test TAO needed

About 5 test TAO: 1 for the subnet lock, up to 1 per miner hotkey registration burn (two
miners), and the rest for fees and the existential deposit. Sources:

- taoswap.org/testnet-faucet: 1 test TAO per claim without a mainnet wallet; needs a browser
  captcha.
- The Bittensor Discord channel for testnet TAO requests.

## Bring-up

```powershell
$env:HERDCAST_WALLET_PATH = "C:\path\outside\repo\wallets"
$env:BT_WALLET_PASSWORD = "<testnet wallet password>"
herdcast deploy --network test             # dry run: balance, cost, fee
herdcast deploy --network test --execute   # register the subnet, prints the netuid
herdcast activate --network test --netuid N --execute
herdcast register --network test --netuid N --hotkey miner-momentum --execute
herdcast register --network test --netuid N --hotkey miner-herd --execute
# each hour
herdcast mine --network test --netuid N --hotkey miner-momentum --kind momentum
herdcast validate --network test --netuid N
```

`scripts/testnet-bringup.sh` runs the first five steps (dry run unless `EXECUTE=1`).

## Not yet verified on testnet

The channel-commitment read (`identity.channel_commitment`) and `set_weights` paths are
written against the bittensor 11.3.8 documentation but have not run against a live subnet,
because there is no subnet yet. The local chain exercises the same round logic.
