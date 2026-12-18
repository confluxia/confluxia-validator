import json
import unittest
from io import BytesIO
from unittest.mock import patch

from confluxia_validator.api import ORIGIN, fetch_inputs


class TestApi(unittest.TestCase):
    @patch('confluxia_validator.api.urlopen')
    def test_inputs_are_public(self, urlopen):
        for epoch_block, query in ((None, ''), (1000, '?epoch_block=1000')):
            urlopen.return_value = BytesIO(json.dumps({'epoch_block': 1000}).encode())
            self.assertEqual(fetch_inputs(epoch_block), {'epoch_block': 1000})
            self.assertEqual(urlopen.call_args.args, (ORIGIN + '/api/v1/rewards/epoch' + query,))


if __name__ == '__main__':
    unittest.main()
