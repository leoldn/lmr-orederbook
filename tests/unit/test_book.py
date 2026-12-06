from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from src.domain.errors import ContractExpiredError, InvalidOrderError
from src.domain.models import Match, Order, Side
from src.engine.book import Exchange, OrderBook

TODAY = date(2026, 1, 1)
Q6 = "GCQ6 Comdty"  # expires 2026-08-31
Z6 = "GCZ6 Comdty"  # expires 2026-12-31


def make_order(side: Side, price: int, quantity: int, contract: str | None = None) -> Order:
    return Order(side, Decimal(price), quantity, contract)


def test_levels_are_sorted_best_first_and_aggregated() -> None:
    # Given an empty book
    book = OrderBook()
    # When non-crossing orders arrive in mixed order, two of them at the same price
    for side, price, quantity in [
        (Side.BUY, 101, 1), (Side.BUY, 103, 1), (Side.BUY, 102, 1), (Side.BUY, 102, 2),
        (Side.SELL, 106, 1), (Side.SELL, 104, 1), (Side.SELL, 105, 1),
    ]:
        assert book.add(make_order(side, price, quantity)) == []
    # Then nothing matches, bids are highest first, asks lowest first, and same-price quantities add up
    assert book.snapshot() == {
        Side.BUY: [(Decimal(103), 1), (Decimal(102), 3), (Decimal(101), 1)],
        Side.SELL: [(Decimal(104), 1), (Decimal(105), 1), (Decimal(106), 1)],
    }


def test_exact_fill_removes_both_orders() -> None:
    # Given a resting ask for 2
    book = OrderBook()
    book.add(make_order(Side.SELL, 100, 2))
    # When a bid for 2 at the same price arrives
    book.add(make_order(Side.BUY, 100, 2))
    # Then the book is empty
    assert book.snapshot() == {Side.BUY: [], Side.SELL: []}


def test_incoming_buy_fills_cheapest_asks_first_and_rests_remainder() -> None:
    # Given asks at 101 and 100
    book = OrderBook()
    dear, cheap = make_order(Side.SELL, 101, 4), make_order(Side.SELL, 100, 3)
    book.add(dear)
    book.add(cheap)
    # When a bid for 10 at 101 arrives
    buy = make_order(Side.BUY, 101, 10)
    matches = book.add(buy)
    # Then it fills 100 then 101, and the remaining 3 rest as a bid
    assert matches == [Match(buy, cheap), Match(replace(buy, quantity=7), dear)]
    assert book.snapshot() == {Side.BUY: [(Decimal(101), 3)], Side.SELL: []}


def test_incoming_sell_fills_highest_bids_first_and_rests_remainder() -> None:
    # Given bids at 100 and 101
    book = OrderBook()
    low, high = make_order(Side.BUY, 100, 3), make_order(Side.BUY, 101, 4)
    book.add(low)
    book.add(high)
    # When an ask for 10 at 100 arrives
    sell = make_order(Side.SELL, 100, 10)
    matches = book.add(sell)
    # Then it fills 101 then 100, and the remaining 3 rest as an ask
    assert matches == [Match(high, sell), Match(low, replace(sell, quantity=6))]
    assert book.snapshot() == {Side.BUY: [], Side.SELL: [(Decimal(100), 3)]}


def test_oldest_order_matches_first_and_keeps_its_place_after_partial_fill() -> None:
    # Given two asks at the same price, and the older one already partly filled
    book = OrderBook()
    first, second = make_order(Side.SELL, 100, 5), make_order(Side.SELL, 100, 5)
    book.add(first)
    book.add(second)
    book.add(make_order(Side.BUY, 100, 2))
    # When another bid arrives
    buy = make_order(Side.BUY, 100, 1)
    matches = book.add(buy)
    # Then it still matches the older ask, with its reduced quantity
    assert matches == [Match(buy, replace(first, quantity=3))]


def test_exchange_does_not_match_across_contracts() -> None:
    # Given a bid on Q6
    exchange = Exchange()
    exchange.add(make_order(Side.BUY, 1500, 2, Q6), TODAY)
    # When an ask at the same price arrives on Z6
    matches = exchange.add(make_order(Side.SELL, 1500, 2, Z6), TODAY)
    # Then nothing matches and each contract has its own book
    assert matches == []
    assert [contract.ticker for contract, _ in exchange.snapshots()] == [Q6, Z6]


@pytest.mark.parametrize(
    ("order", "today", "error"),
    [
        (make_order(Side.BUY, 1500, 1), TODAY, InvalidOrderError),
        (make_order(Side.BUY, 1500, 1, Q6), date(2026, 9, 1), ContractExpiredError),
    ],
    ids=["no contract", "expired contract"],
)
def test_exchange_rejects_invalid_orders(order: Order, today: date, error: type[Exception]) -> None:
    # Given an order without a contract, or on a contract that has expired
    # When it is added
    # Then it is rejected
    with pytest.raises(error):
        Exchange().add(order, today)


def test_exchange_filters_and_expires_by_expiry_date() -> None:
    # Given books for Z6 and Q6
    exchange = Exchange()
    exchange.add(make_order(Side.BUY, 1550, 1, Z6), TODAY)
    exchange.add(make_order(Side.BUY, 1500, 1, Q6), TODAY)
    # When filtering by Q6's expiry date
    expiring = exchange.snapshots(expiring_by=date(2026, 8, 31))
    # Then only Q6 is listed
    assert [contract.ticker for contract, _ in expiring] == [Q6]

    # When the contracts are expired as of a date after Q6's expiry
    expired = exchange.expire(date(2026, 9, 1))
    # Then Q6 is removed and only Z6 remains
    assert [contract.ticker for contract in expired] == [Q6]
    assert [contract.ticker for contract, _ in exchange.snapshots()] == [Z6]
