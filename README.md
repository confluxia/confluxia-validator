# Confluxia validator

Commits the Confluxia subnet's miner weights once per epoch. The validator fetches each finished epoch's inputs from the Confluxia API and calculates the weights itself. The formula is in [scoring.py](confluxia_validator/scoring.py), an identical copy of the backend's, and [docs/rewards.md](https://github.com/confluxia/confluxia-mono/blob/main/docs/rewards.md) explains it.

## What the weights pay

For each epoch, every miner gets a score: the gas its linked wallets spent on pool deposits and withdrawals, plus the protocol fee of withdrawals to its linked wallets times the admin's 100–200% rate, plus its relay reward. Miners do not get their score. They share the epoch's protocol fees, paid by all users, in proportion to their scores, up to the epoch's miner emission. A miner's weight is its share divided by the miner emission. The subnet owner's hotkey gets the remaining weight, and Bittensor burns or recycles that part.

Fees are small on testnet, so miners' weights are small and the owner's weight is close to 100%. That is intended.

## Check the rewards

A validator can recalculate the last finished epoch without committing anything. The hotkey signs the request, so the API must accept it as a validator. Add `--wallet` and `--hotkey` as under [Run](#run).

```sh
confluxia-validator --check
confluxia-validator --check --transactions
confluxia-validator --check --epoch-block 8687717
```

It reads `POST /api/v1/rewards/epoch`: the linked wallets of every miner, the gas and fee of each scored transaction, every protocol fee of the epoch, the relays, the fee rate, the alpha price, the miner emission and the registered hotkeys. `--transactions` lists each transaction hash, so you can look it up on chain. `--epoch-block` selects an earlier epoch by its closing block. The check proves that the formula was applied to the inputs correctly. It cannot prove that the API left nothing out.

## Install

From this directory, with Python 3.11 or later:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

## Run

```sh
confluxia-validator --wallet validator --hotkey default --dry-run
confluxia-validator --wallet validator --hotkey default
```

The hotkey must be registered with a validator permit, and the API must accept it as a validator: listed in the backend's `VALIDATOR_HOTKEYS`, added by an admin, or any permit holder when the backend sets `VALIDATOR_PERMIT_ACCESS=true`. `--dry-run` shows the weights without committing them. `--once` commits for the current epoch and stops.

Without those options the command keeps running. Every minute it reads the finalized chain. When a new epoch has started, it signs for the finished epoch's inputs, calculates the weights, maps the hotkeys to UIDs from its own chain read and commits them. Hotkeys that left the subnet give their weight to the owner. It commits once per epoch, also after a restart, because it compares the chain's record of its last weight update with the epoch block. It logs when the admin has switched relaying off. After an error it logs the reason and tries again a minute later.

SN727 has commit-reveal switched on. The SDK commits the weights, and the chain reveals them an epoch later.

### Keep it running

Bittensor ignores a validator's weights once it has not set any for the subnet's `activity_cutoff`, 5,000 blocks or about 17 hours on SN727. If no validator has current weights, the chain shares the emission by stake instead: every staked hotkey gets a little alpha each epoch, and no miner is paid for its work. Check `last_update` of your UID in `GET /api/v1/subnet` if miners report this.

Run it under a process manager. For example, with systemd:

```ini
[Service]
User=validator
WorkingDirectory=/path/to/validator
ExecStart=/path/to/validator/.venv/bin/confluxia-validator
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

## Settings

The validator reads these from the environment, or from `.env` in the directory where you run it. See [.env.example](.env.example). An option on the command line wins over a setting.

| Setting | Default | Purpose |
|---|---|---|
| `CONFLUXIA_WALLET` | `validator` | Wallet (coldkey) name, the default of `--wallet` |
| `CONFLUXIA_HOTKEY` | `default` | Hotkey name, the default of `--hotkey` |
| `CONFLUXIA_WALLET_PATH` | `~/.bittensor/wallets` | The default of `--wallet-path` |
| `CONFLUXIA_CHAIN_ID` | `945` | `945` is testnet, `964` is mainnet |
| `CONFLUXIA_NETUID` | `727` | The subnet |
| `CONFLUXIA_API_URL` | `https://app.confluxia.io` | The Confluxia backend. Signed requests name it as their audience, so it must match the backend's `AUTH_AUDIENCE`. |

Use names only for the wallet and hotkey, never keys or paths. For example:

```
CONFLUXIA_WALLET=confluxia-test
CONFLUXIA_HOTKEY=validator
```

With these set, `confluxia-validator` needs no options.

## Development

Run `python -m unittest discover -s tests -v`. The tests are offline.
