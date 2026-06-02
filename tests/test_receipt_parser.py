import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import receipt_parser


class IntegerParsingTest(unittest.TestCase):
    def test_decimal_and_hex(self):
        self.assertEqual(receipt_parser._as_int('21000', 'gasUsed'), 21000)
        self.assertEqual(receipt_parser._as_int('0x5208', 'gasUsed'), 21000)
        self.assertEqual(receipt_parser._as_int(None, 'gasUsed'), 0)

    def test_bad_number_raises(self):
        with self.assertRaises(receipt_parser.ReceiptError):
            receipt_parser._as_int('not-a-number', 'gasUsed')


class StatusTest(unittest.TestCase):
    def test_known_values(self):
        cases = [
            ('0x1', 'success'),
            ('0x0', 'failed'),
            (1, 'success'),
            (0, 'failed'),
            (True, 'success'),
            (False, 'failed'),
            (None, 'unknown'),
            ('0x2', 'unknown'),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(receipt_parser.normalise_status(value), expected)


class ReceiptMappingTest(unittest.TestCase):
    def test_hash_fallback_and_log_count(self):
        receipt = receipt_parser.Receipt.from_mapping(
            {
                'hash': '0xabc',
                'blockNumber': '0x10',
                'gasUsed': '0x5208',
                'status': '0x1',
                'logs': [{'address': '0x1'}, {'address': '0x2'}],
            }
        )
        self.assertEqual(receipt.tx_hash, '0xabc')
        self.assertEqual(receipt.block, 16)
        self.assertEqual(receipt.gas_used, 21000)
        self.assertEqual(receipt.log_count, 2)
        self.assertFalse(receipt.failed)

    def test_logs_must_be_array(self):
        with self.assertRaises(receipt_parser.ReceiptError):
            receipt_parser.Receipt.from_mapping({'logs': 'nope'})


class LoadReceiptsTest(unittest.TestCase):
    def _write(self, payload):
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        with handle:
            json.dump(payload, handle)
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    def test_array_and_wrapped_object(self):
        array_path = self._write([{'hash': '0x1', 'gasUsed': '0x1', 'logs': []}])
        wrapped_path = self._write({'receipts': [{'hash': '0x2', 'gasUsed': 2, 'logs': []}]})
        self.assertEqual(receipt_parser.load_receipts(array_path)[0].gas_used, 1)
        self.assertEqual(receipt_parser.load_receipts(wrapped_path)[0].gas_used, 2)

    def test_invalid_json_raises(self):
        path = Path(tempfile.mkdtemp()) / 'bad.json'
        path.write_text('{', encoding='utf-8')
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(receipt_parser.ReceiptError):
            receipt_parser.load_receipts(path)


class CommandLineTest(unittest.TestCase):
    def test_failed_only_filters_rows(self):
        payload = [
            {'hash': '0x1', 'blockNumber': 1, 'gasUsed': 100, 'status': '0x1', 'logs': []},
            {'hash': '0x2', 'blockNumber': 2, 'gasUsed': 200, 'status': '0x0', 'logs': [{}, {}]},
        ]
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as handle:
            json.dump(payload, handle)
            path = Path(handle.name)
        self.addCleanup(path.unlink, missing_ok=True)
        output = io.StringIO()
        with redirect_stdout(output):
            code = receipt_parser.main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        text = output.getvalue()
        self.assertIn('0x2', text)
        self.assertNotIn('0x1', text)
        self.assertIn('1 receipt(s), gas used 200, failed 1', text)

    def test_quiet_prints_summary_only(self):
        payload = [{'hash': '0x3', 'blockNumber': 3, 'gasUsed': 50, 'status': '0x0', 'logs': []}]
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as handle:
            json.dump(payload, handle)
            path = Path(handle.name)
        self.addCleanup(path.unlink, missing_ok=True)
        output = io.StringIO()
        with redirect_stdout(output):
            code = receipt_parser.main([str(path), '--quiet'])
        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue().strip(), '1 receipt(s), gas used 50, failed 1')


if __name__ == '__main__':
    unittest.main()
