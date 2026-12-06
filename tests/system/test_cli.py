import subprocess
import sys

EXPECTED_OUTPUT = """\
BUY ORDERS:
Price: 102, Quantity: 5
Price: 101, Quantity: 3

SELL ORDERS:
Price: 103, Quantity: 4
Price: 104, Quantity: 2

Match: BUY 5@102 with SELL 1@102

BUY ORDERS:
Price: 102, Quantity: 4
Price: 101, Quantity: 3

SELL ORDERS:
Price: 103, Quantity: 4
Price: 104, Quantity: 2

Match: BUY 2@1500 with SELL 2@1500 on GCQ6 Comdty

GCQ6 Comdty:
No open orders.

Match: BUY 3@1550 with SELL 1@1550 on GCZ6 Comdty

GCZ6 Comdty:
BUY ORDERS:
Price: 1550, Quantity: 2
"""


def test_orderbook_script_prints_expected_output() -> None:
    # Given the test order files and a date before their contracts expire
    files = [
        "tests/test_samples/orders.jsonl",
        "tests/test_samples/crossing_order.jsonl",
        "tests/test_samples/futures.jsonl",
    ]
    # When orderbook.py is run on them from the project root
    result = subprocess.run(
        [sys.executable, "orderbook.py", *files, "--today", "2026-01-01"],
        capture_output=True,
        text=True,
        check=True,
    )
    # Then it prints the expected output for all three stages and nothing to stderr
    assert result.stdout == EXPECTED_OUTPUT
    assert result.stderr == ""
