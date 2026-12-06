from decimal import Decimal

from src.domain.models import Match, Order, Side, Snapshot

EMPTY_BOOK = "No open orders."


def render_book(snapshot: Snapshot) -> str:
    """Only non-empty sides are shown; an empty book renders as EMPTY_BOOK."""
    sections = []
    for side in Side:
        levels = snapshot[side]
        if not levels:
            continue
        lines = [f"{side} ORDERS:"]
        for price, quantity in levels:
            lines.append(f"Price: {_format_price(price)}, Quantity: {quantity}")
        sections.append("\n".join(lines))
    return "\n\n".join(sections) or EMPTY_BOOK


def render_match(match: Match) -> str:
    text = f"Match: {_format_order(match.buy)} with {_format_order(match.sell)}"
    if match.buy.contract:
        text += f" on {match.buy.contract}"
    return text


def render_contract(ticker: str, snapshot: Snapshot) -> str:
    return f"{ticker}:\n{render_book(snapshot)}"


def _format_order(order: Order) -> str:
    return f"{order.side} {order.quantity}@{_format_price(order.price)}"


def _format_price(price: Decimal) -> str:
    return f"{price.normalize():f}"
