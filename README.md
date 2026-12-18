# Confluxia validator

Commits the Confluxia subnet's miner weights once per epoch. The Confluxia API calculates the weights. See [Rewards](../backend/README.md#rewards) for the formula.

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

The hotkey must be registered with a validator permit, and the backend must accept it through `VALIDATOR_HOTKEYS` or `VALIDATOR_PERMIT_ACCESS`. `--dry-run` shows the weights without committing them. `--once` commits for the current epoch and stops.

Without those options the command keeps running. Every minute it checks for a new epoch, fetches that epoch's weights from the API, maps the hotkeys to UIDs from its own chain read and commits them. The SDK handles commit-reveal. It commits once per epoch, also after a restart, and retries after an outage. Weights that are already on chain stay active meanwhile. The validator trusts the API's amounts. Weights pay each miner for the finished epoch: gas of its linked wallets' deposits and withdrawals (times the admin's 100–200% percentage), plus relaying. It logs when the admin has switched relaying off, but still commits the API's weights.

Run it under a process manager. For example, with systemd:

```ini
[Service]
User=validator
ExecStart=/path/to/validator/.venv/bin/confluxia-validator --wallet validator --hotkey default
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

## Network settings

Set `CONFLUXIA_CHAIN_ID` and `CONFLUXIA_NETUID` in the environment or in `.env` in the directory where you run the command. See [.env.example](.env.example). They default to `945` and `727`. Chain `964` selects Bittensor mainnet.

## Development

Run `python -m unittest discover -s tests -v`. The tests are offline.
