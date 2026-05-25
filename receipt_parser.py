#!/usr/bin/env python3
'''Read transaction receipts from JSON and report gas used and log counts.'''

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence


class ReceiptError(ValueError):
    '''Raised when receipt JSON cannot be interpreted.'''


def _as_int(value: Any, field: str) -> int:
    '''Convert decimal integers and 0x-prefixed strings to int.'''
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return 0
        try:
            return int(text, 16) if text.lower().startswith('0x') else int(text)
        except ValueError as exc:
            raise ReceiptError(f'{field} is not an integer: {value!r}') from exc
    raise ReceiptError(f'{field} has unsupported type: {type(value).__name__}')


def normalise_status(value: Any) -> str:
    '''Return success, failed, or unknown for common receipt status values.'''
    if value is None:
        return 'unknown'
    if isinstance(value, bool):
        return 'success' if value else 'failed'
    if isinstance(value, int):
        if value == 1:
            return 'success'
        if value == 0:
            return 'failed'
        return 'unknown'
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {'0x1', '1', 'success', 'true'}:
            return 'success'
        if text in {'0x0', '0', 'failed', 'false'}:
            return 'failed'
    return 'unknown'


def _identifier(value: Any) -> str:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return 'unknown'


@dataclass(frozen=True)
class Receipt:
    '''Normalized fields needed for the report.'''

    tx_hash: str
    block: int
    gas_used: int
    status: str
    log_count: int

    @property
    def failed(self) -> bool:
        return self.status == 'failed'

    @classmethod
    def from_mapping(cls, item: Any) -> 'Receipt':
        if not isinstance(item, dict):
            raise ReceiptError('each receipt must be a JSON object')
        logs = item.get('logs', [])
        if logs is None:
            logs = []
        if not isinstance(logs, list):
            raise ReceiptError('logs must be an array')
        return cls(
            tx_hash=_identifier(item.get('transactionHash') or item.get('hash')),
            block=_as_int(item.get('blockNumber'), 'blockNumber'),
            gas_used=_as_int(item.get('gasUsed'), 'gasUsed'),
            status=normalise_status(item.get('status')),
            log_count=len(logs),
        )


def _items(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if 'receipts' in payload:
            receipts = payload['receipts']
            if not isinstance(receipts, list):
                raise ReceiptError('receipts must be an array')
            return receipts
        return [payload]
    raise ReceiptError('top-level JSON must be an object or array')


def load_receipts(path: Path) -> list[Receipt]:
    '''Load and normalize every receipt in a JSON file.'''
    try:
        text = path.read_text(encoding='utf-8')
    except OSError as exc:
        raise ReceiptError(f'cannot read {path}: {exc}') from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReceiptError(f'invalid JSON in {path}: {exc}') from exc
    return [Receipt.from_mapping(item) for item in _items(payload)]


def format_receipt(receipt: Receipt) -> str:
    return (
        f'{receipt.tx_hash}  block {receipt.block}  '
        f'gas {receipt.gas_used}  logs {receipt.log_count}  {receipt.status}'
    )


def summarise(receipts: Sequence[Receipt]) -> str:
    total_gas = sum(receipt.gas_used for receipt in receipts)
    failed = sum(1 for receipt in receipts if receipt.failed)
    return f'{len(receipts)} receipt(s), gas used {total_gas}, failed {failed}'


def select_receipts(receipts: Iterable[Receipt], failed_only: bool) -> list[Receipt]:
    if not failed_only:
        return list(receipts)
    return [receipt for receipt in receipts if receipt.failed]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='receipt_parser',
        description='Report gas used and log counts from transaction receipts.',
    )
    parser.add_argument(
        'receipts',
        type=Path,
        help='JSON file with one receipt, an array, or a receipts wrapper',
    )
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='show only receipts whose status is failed',
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='hide per-receipt rows and print only the summary',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.receipts)
    except ReceiptError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    selected = select_receipts(receipts, args.failed_only)
    if not selected:
        print('no matching receipts')
        return 0
    if not args.quiet:
        for receipt in selected:
            print(format_receipt(receipt))
    print(summarise(selected))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
