# receipt-lens

A small, stdlib-only command line tool for reading Ethereum-style transaction
receipts from JSON and printing gas used plus log counts. It is meant for quick
debugging, test fixtures, and learning how receipt fields are shaped.

## Quick start

Run it against the included fixture:

```sh
python receipt_parser.py tests/fixtures/receipts.json --failed-only
```

Example output:

```text
0x9c1f...c02a  block 101  gas 51234  logs 2  failed
0x7d2e...41bb  block 104  gas 21000  logs 0  failed
2 receipt(s), gas used 72234, failed 2
```

No install step is required. Python 3.10 or newer is enough.

## Input format

The file can be a single receipt object, an array of receipts, or an object with
a `receipts` array. The parser looks for these fields:

| Field | Meaning | Accepted values |
| --- | --- | --- |
| `transactionHash` or `hash` | Receipt identifier | string |
| `blockNumber` | Block number | integer or `0x` hex string |
| `gasUsed` | Gas consumed | integer or `0x` hex string |
| `status` | Execution result | `0x1`, `0x0`, `1`, `0`, `true`, `false` |
| `logs` | Event logs | array |

Missing numeric fields default to `0`. Missing or unknown status values are
reported as `unknown`.

## Command line options

```text
python receipt_parser.py RECEIPTS [--failed-only] [--quiet]
```

- `RECEIPTS` is the path to a JSON file.
- `--failed-only` keeps receipts whose status is failed.
- `--quiet` hides per-receipt rows and prints only the summary line.

Exit codes:

- `0` means the file was parsed and the requested rows were printed.
- `2` means the file was missing, unreadable, or not valid receipt JSON.

## How it works

The parser loads the whole JSON document with `json`, normalizes hex numbers,
classifies the status, and counts the `logs` array. Filtering happens after
parsing so the summary always reflects the selected rows. The code stays in one
module so it is easy to follow in a classroom or pairing session.

## Development and tests

Run the test suite from the repository root:

```sh
python -m unittest discover -s tests -v
```

The tests cover hex conversion, status variants, wrapped input objects, failed
receipt filtering, and the fixture file. The project uses only the Python
standard library and has no runtime dependencies.

## Limitations

This is a read-only reporting tool. It does not talk to a node, verify
signatures, decode event payloads, or validate chain IDs. Duplicate transaction
hashes are printed as separate rows because the parser does not deduplicate
input.
