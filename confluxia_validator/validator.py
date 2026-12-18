"""Validator: once per epoch, fetch the finished epoch's weights from the API and commit them on chain."""
import math
import time

import bittensor as bt

from .api import CHAIN, NETUID, NETWORK, Error, fetch_weights, relay_state

POLL_SECONDS = 60


def log(text):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), text, flush=True)


def tao(wei):
    return f'{int(wei) / 10**18:.6f}'


def to_uids(data, epoch, uids):
    """Check the API's answer and map its hotkeys to UIDs. The owner takes the weight of hotkeys that left."""
    if (data['chain_id'], data['netuid']) != (CHAIN, NETUID):
        raise Error('The API returned weights for another subnet.')
    if data['epoch_block'] != epoch:
        raise Error(f"The API has weights for epoch {data['epoch_block']}, but the chain is at {epoch}.")
    if data['owner_hotkey'] not in uids:
        raise Error('The subnet owner hotkey is not registered.')
    result = {}
    for row in data['weights']:
        weight = float(row['weight'])
        if not math.isfinite(weight) or weight < 0:
            raise Error('The API returned an invalid weight.')
        uid = uids.get(row['hotkey'], uids[data['owner_hotkey']])
        result[uid] = result.get(uid, 0) + weight
    if not math.isclose(sum(result.values()), 1, abs_tol=1e-6):
        raise Error('The API returned weights that do not add up to 1.')
    return result


def step(wallet, dry_run=False, done=None):
    """Commit weights if this epoch has none yet. Return the epoch that is taken care of."""
    hotkey = wallet.hotkey.ss58_address
    with bt.Subtensor(NETWORK) as client:
        chain = client.at(client.finalized_block)
        epoch = chain.epochs.epoch_status(NETUID)['last_epoch_block']
        if epoch == done and not dry_run:
            return epoch
        neurons = chain.subnets.metagraph(NETUID, commitments=False).neurons
        me = next((n for n in neurons if n.hotkey == hotkey), None)
        if not dry_run:
            if me is None:
                raise Error(f'Hotkey {hotkey} is not registered on SN{NETUID}.')
            if not me.validator_permit:
                raise Error(f'UID {me.uid} has no validator permit. It needs more stake.')
            # The chain records the block of a commit, so a restart does not commit twice.
            if me.last_update > epoch:
                log(f'Epoch {epoch}: weights were already committed at block {me.last_update}.')
                return epoch
        data = fetch_weights(wallet.hotkey)
        weights = to_uids(data, epoch, {n.hotkey: n.uid for n in neurons})
        names = {n.uid: n.hotkey for n in neurons}
        if 'miner_emission_epoch_wei' in data:
            log(f"Epoch {epoch}: miner emission {tao(data['miner_emission_epoch_wei'])} TAO for {data['epoch_blocks']} blocks")
        else:
            log(f"Epoch {epoch}: miner emission {tao(data.get('miner_emission_24h_wei', 0))} TAO per day")
        if relay_state() is False:
            log('Relaying is switched off by the admin. Relay rewards only cover relays finalized earlier.')
        for uid, weight in sorted(weights.items(), key=lambda item: -item[1]):
            owner = ' · owner, burned by the chain' if names[uid] == data['owner_hotkey'] else ''
            print(f'  UID {uid:>3}  {weight:>8.3%}  {names[uid]}{owner}', flush=True)
        if dry_run:
            log('Dry run. Nothing was committed.')
            return epoch
        client.execute(bt.SetWeights(netuid=NETUID, weights=weights), wallet, retries=2).raise_for_failure()
        log(f'Epoch {epoch}: weights committed.')
        return epoch


def run(wallet, dry_run=False, once=False):
    if dry_run or once:
        step(wallet, dry_run)
        return
    log(f'Validator {wallet.hotkey.ss58_address} on SN{NETUID} {NETWORK}')
    done = None
    while True:
        try:
            handled = step(wallet, done=done)
            if handled != done:
                # Each new epoch is picked up within a minute of starting: the API's weights for the epoch that
                # just ended are fetched and committed once. Everything in between is waiting.
                log(f'Epoch {handled} is done. Waiting for the next epoch.')
            done = handled
        except Exception as exc:
            # Weights already on chain stay active. Keep running through API and network outages.
            log(f'{exc if isinstance(exc, Error) else f"{type(exc).__name__}: {exc}"} Retrying in {POLL_SECONDS}s.')
        time.sleep(POLL_SECONDS)
