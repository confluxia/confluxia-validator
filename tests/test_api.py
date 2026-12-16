import time
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

from confluxia_validator.api import CHAIN, ORIGIN, Error, fetch_weights


class TestApi(unittest.TestCase):
    def setUp(self):
        self.key = MagicMock(ss58_address='validator')
        self.key.sign.return_value = b'0' * 64
        challenge, expires = str(uuid4()), datetime.fromtimestamp(int(time.time()) + 300, timezone.utc)
        self.message = '\n'.join((
            'Confluxia authentication v1', f'Audience: {ORIGIN}', f'Chain ID: {CHAIN}', 'Action: validator_weights',
            'Hotkey: validator', 'EVM address: -', f'Nonce: {challenge}', f'Expires at: {int(expires.timestamp())}'))
        self.challenge = dict(challenge_id=challenge, expires_at=expires.isoformat(), message=self.message)

    @patch('confluxia_validator.api.post')
    def test_signs_the_challenge(self, post):
        post.side_effect = [self.challenge, 'weights']
        self.assertEqual(fetch_weights(self.key), 'weights')
        self.key.sign.assert_called_once_with(self.message.encode())
        path, body = post.call_args.args
        self.assertEqual((path, body['hotkey_signature']), ('validators/weights', '0x' + '30' * 64))

    @patch('confluxia_validator.api.post')
    def test_refuses_to_sign_another_message(self, post):
        post.return_value = self.challenge | {'message': self.message.replace('validator_weights', 'attach_address')}
        with self.assertRaises(Error):
            fetch_weights(self.key)
        self.key.sign.assert_not_called()


if __name__ == '__main__':
    unittest.main()
