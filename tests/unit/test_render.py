from decimal import Decimal

import pytest

from src.domain.models import Match, Order, Side
from src.presentation.render import EMPTY_BOOK, render_book, render_contract, render_match


def test_empty_book() -> None:
    # Given a snapshot with no orders
    # When it is rendered
    # Then it shows the empty-book message
    assert render_book({Side.BUY: [], Side.SELL: []}) == EMPTY_BOOK


def test_both_sides_are_rendered_bids_first() -> None:
    # Given a snapshot with one level on each side
    snapshot = {Side.BUY: [(Decimal(1), 1)], Side.SELL: [(Decimal(2), 3)]}
    # When it is rendered
    text = render_book(snapshot)
    # Then bids come first, separated from asks by a blank line
    assert text == "BUY ORDERS:\nPrice: 1, Quantity: 1\n\nSELL ORDERS:\nPrice: 2, Quantity: 3"


@pytest.mark.parametrize("price", ["100.00", "1e2"])
def test_price_is_plain_decimal(price: str) -> None:
    # Given a price with trailing zeros or an exponent
    # When it is rendered
    text = render_book({Side.BUY: [(Decimal(price), 1)], Side.SELL: []})
    # Then it shows as a plain number
    assert text == "BUY ORDERS:\nPrice: 100, Quantity: 1"


def test_match_on_contract() -> None:
    # Given a match between two orders on a contract
    buy = Order(Side.BUY, Decimal(1500), 2, "GCQ6 Comdty")
    sell = Order(Side.SELL, Decimal(1500), 2, "GCQ6 Comdty")
    # When it is rendered
    text = render_match(Match(buy, sell))
    # Then it shows both orders and the contract
    assert text == "Match: BUY 2@1500 with SELL 2@1500 on GCQ6 Comdty"


def test_contract_header_and_only_non_empty_side() -> None:
    # Given a contract snapshot with only bids
    snapshot = {Side.BUY: [(Decimal(1550), 2)], Side.SELL: []}
    # When it is rendered
    text = render_contract("GCZ6 Comdty", snapshot)
    # Then the ticker heads the book and the empty ask side is left out
    assert text == "GCZ6 Comdty:\nBUY ORDERS:\nPrice: 1550, Quantity: 2"
