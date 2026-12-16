"""Command line of the Confluxia validator."""
import argparse
import re
import sys
from pathlib import Path

import bittensor as bt

from .api import CHAIN, NETUID, NETWORK, Error
from .validator import run


def name(value):
    if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", value):
        raise argparse.ArgumentTypeError("Use a wallet or key name, not a path.")
    return value


def parser():
    cli = argparse.ArgumentParser(
        prog="confluxia-validator", description=f"Commit SN{NETUID} weights once per epoch · Bittensor {NETWORK} ({CHAIN})")
    cli.add_argument("--wallet", type=name, default="validator", help="Bittensor wallet (default: %(default)s)")
    cli.add_argument("--hotkey", type=name, default="default", help="Hotkey name (default: %(default)s)")
    cli.add_argument("--wallet-path", default="~/.bittensor/wallets", help="Wallet directory (default: %(default)s)")
    cli.add_argument("--dry-run", action="store_true", help="Show the weights once without committing them")
    cli.add_argument("--once", action="store_true", help="Commit for the current epoch, then stop")
    return cli


def main():
    args = parser().parse_args()
    try:
        wallet = bt.Wallet(name=args.wallet, hotkey=args.hotkey, path=str(Path(args.wallet_path).expanduser()))
        try:
            wallet.hotkey
        except (ValueError, OSError, RuntimeError) as exc:
            raise Error("Cannot open the selected hotkey. Check --wallet and --hotkey.") from exc
        run(wallet, args.dry_run, args.once)
    except KeyboardInterrupt:
        print("Stopped.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Error: {exc if isinstance(exc, Error) else f'{type(exc).__name__}: {exc}'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
