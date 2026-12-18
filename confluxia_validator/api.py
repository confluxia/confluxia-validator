"""Settings and requests to the Confluxia API."""
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

ORIGIN = "https://app.confluxia.io"
NETWORKS = {945: "test", 964: "finney"}


def raw_setting(name):
    """Read NAME from the environment, then from .env in the current directory."""
    value = os.environ.get(name, "").strip()
    if not value and Path(".env").is_file():
        for line in Path(".env").read_text().splitlines():
            key, _, found = line.partition("=")
            if key.strip() == name:
                value = found.split("#")[0].strip()
    return value


def key_name_setting(name, default):
    """A wallet or key name from the environment or .env. It becomes the default of the matching option."""
    value = raw_setting(name)
    if not value:
        return default
    if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", value):
        raise SystemExit(f"Error: {name} must be a wallet or key name, not a path.")
    return value


def setting(name, default, maximum):
    value = raw_setting(name)
    if not value:
        return default
    if not value.isascii() or not value.isdigit() or not 0 < int(value) <= maximum:
        raise SystemExit(f"Error: {name} must be a whole number from 1 to {maximum}.")
    return int(value)


CHAIN = setting("CONFLUXIA_CHAIN_ID", 945, 2**63 - 1)
NETUID = setting("CONFLUXIA_NETUID", 727, 2**16 - 1)
if CHAIN not in NETWORKS:
    raise SystemExit("Error: CONFLUXIA_CHAIN_ID must be 945 (testnet) or 964 (mainnet).")
NETWORK = NETWORKS[CHAIN]
# Defaults for --wallet (the coldkey wallet name), --hotkey and --wallet-path. The options still override them.
WALLET = key_name_setting("CONFLUXIA_WALLET", "validator")
HOTKEY = key_name_setting("CONFLUXIA_HOTKEY", "default")
WALLET_PATH = raw_setting("CONFLUXIA_WALLET_PATH") or "~/.bittensor/wallets"


class Error(Exception):
    pass


def relay_state():
    """Whether the admin has switched relaying off. None if the API does not say."""
    try:
        with urlopen(ORIGIN + "/api/v1/relay", timeout=30) as response:
            return json.load(response).get("open")
    except (HTTPError, OSError, ValueError):
        return None


def fetch_inputs(epoch_block=None):
    """The public inputs of the latest finished epoch, or of an earlier one. No key is needed."""
    query = "" if epoch_block is None else f"?epoch_block={int(epoch_block)}"
    try:
        with urlopen(ORIGIN + "/api/v1/rewards/epoch" + query, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        raise Error(f"API request failed (HTTP {exc.code}).") from None
