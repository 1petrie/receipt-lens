import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import receipt_parser


class EmptyFilterTest(unittest.TestCase):
    def test_failed_only_with_no_failures(self):
        payload = [
            {
                'transactionHash': '0xabc',
                'blockNumber': '0x1',
                'gasUsed': '0x5208',
                'status': '0x1',
                'logs': [],
            }
        ]
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as handle:
            json.dump(payload, handle)
            path = Path(handle.name)
        self.addCleanup(path.unlink, missing_ok=True)
        output = io.StringIO()
        with redirect_stdout(output):
            code = receipt_parser.main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue().strip(), 'no matching receipts')


if __name__ == '__main__':
    unittest.main()
