from datetime import date

from src.domain.models import parse_order
from src.engine.book import Exchange, OrderBook
from src.presentation.render import render_book, render_contract, render_match

STAGE1_BOOK = (
    "BUY ORDERS:\n"
    "Price: 102, Quantity: 5\n"
    "Price: 101, Quantity: 3\n"
    "\n"
    "SELL ORDERS:\n"
    "Price: 103, Quantity: 4\n"
    "Price: 104, Quantity: 2"
)


def test_stage1_and_stage2_orders_are_booked_matched_and_rendered() -> None:
    # Given the Stage 1 sample orders added to an empty book
    book = OrderBook()
    for data in [
        {"type": "BUY", "price": 102, "quantity": 5},
        {"type": "SELL", "price": 104, "quantity": 2},
        {"type": "BUY", "price": 101, "quantity": 3},
        {"type": "SELL", "price": 103, "quantity": 4},
    ]:
        book.add(parse_order(data))
    assert render_book(book.snapshot()) == STAGE1_BOOK

    # When the Stage 2 crossing sell order arrives
    matches = book.add(parse_order({"type": "SELL", "price": 102, "quantity": 1}))
    # Then it matches the best bid and reduces it by 1
    assert [render_match(match) for match in matches] == ["Match: BUY 5@102 with SELL 1@102"]
    assert render_book(book.snapshot()) == STAGE1_BOOK.replace("102, Quantity: 5", "102, Quantity: 4")


def test_stage3_futures_match_only_within_their_contract() -> None:
    # Given an empty exchange, as of a date before the sample contracts expire
    exchange = Exchange()
    today = date(2026, 1, 1)
    # When the Stage 3 orders arrive
    matches = []
    for data in [
        {"type": "BUY", "price": 1500, "quantity": 2, "contract": "GCQ6 Comdty"},
        {"type": "SELL", "price": 1500, "quantity": 2, "contract": "GCQ6 Comdty"},
        {"type": "BUY", "price": 1550, "quantity": 3, "contract": "GCZ6 Comdty"},
        {"type": "SELL", "price": 1550, "quantity": 1, "contract": "GCZ6 Comdty"},
    ]:
        matches.extend(exchange.add(parse_order(data), today))
    # Then each contract matches on its own, and the books match the expected output
    assert [render_match(match) for match in matches] == [
        "Match: BUY 2@1500 with SELL 2@1500 on GCQ6 Comdty",
        "Match: BUY 3@1550 with SELL 1@1550 on GCZ6 Comdty",
    ]
    rendered = [render_contract(contract.ticker, snapshot) for contract, snapshot in exchange.snapshots()]
    assert rendered == [
        "GCQ6 Comdty:\nNo open orders.",
        "GCZ6 Comdty:\nBUY ORDERS:\nPrice: 1550, Quantity: 2",
    ]
