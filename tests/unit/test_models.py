from datetime import date
from decimal import Decimal

import pytest

from src.domain.errors import InvalidOrderError
from src.domain.models import Order, Side, parse_contract, parse_order

TODAY = date(2026, 1, 1)


@pytest.mark.parametrize(
    ("ticker", "expiry"),
    [
        ("GCF6 Comdty", date(2026, 1, 31)),
        ("GCQ6 Comdty", date(2026, 8, 31)),
        ("GCG8 Comdty", date(2028, 2, 29)),  # leap year
        ("GCZ5 Comdty", date(2035, 12, 31)),  # year digit already passed: next decade
    ],
)
def test_contract_expires_on_last_day_of_coded_month(ticker: str, expiry: date) -> None:
    # Given a ticker and today's date
    # When it is parsed
    contract = parse_contract(ticker, TODAY)
    # Then the expiry is the last day of the coded month and year
    assert contract.expiry == expiry


@pytest.mark.parametrize("ticker", ["GCQ6", "GCA6 Comdty", "gcq6 comdty"])
def test_malformed_ticker_is_rejected(ticker: str) -> None:
    # Given a malformed ticker
    # When it is parsed
    # Then it is rejected
    with pytest.raises(InvalidOrderError):
        parse_contract(ticker, TODAY)


def test_valid_input_becomes_order() -> None:
    # Given raw input with a string price and a contract
    data = {"type": "SELL", "price": "100.10", "quantity": 1, "contract": "GCQ6 Comdty"}
    # When it is parsed
    order = parse_order(data)
    # Then every field is kept, with the price as an exact Decimal
    assert order == Order(Side.SELL, Decimal("100.10"), 1, "GCQ6 Comdty", id=order.id)


def test_each_order_gets_a_unique_id() -> None:
    # Given the same raw input twice
    data = {"type": "BUY", "price": 102, "quantity": 5}
    # When both are parsed
    first, second = parse_order(data), parse_order(data)
    # Then the orders have different ids
    assert first.id != second.id


@pytest.mark.parametrize(
    "data",
    [
        {"type": "HOLD", "price": 1, "quantity": 1},
        {"type": "BUY", "price": 0, "quantity": 1},
        {"type": "BUY", "price": 1.5, "quantity": 1},
        {"type": "BUY", "price": "abc", "quantity": 1},
        {"type": "BUY", "price": True, "quantity": 1},
        {"type": "BUY", "price": 1, "quantity": 0},
        {"type": "BUY", "price": 1, "quantity": 2.5},
        {"type": "BUY", "price": 1, "quantity": 1, "contract": 42},
    ],
)
def test_invalid_input_is_rejected(data: dict[str, object]) -> None:
    # Given raw input with one invalid field
    # When it is parsed
    # Then it is rejected
    with pytest.raises(InvalidOrderError):
        parse_order(data)
