import argparse
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.domain.models import Match, parse_order
from src.engine.book import Exchange, OrderBook
from src.presentation.render import render_book, render_contract, render_match


def main() -> None:
    parser = argparse.ArgumentParser(description="Feed JSON Lines order files through the order book.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()

    book, exchange = OrderBook(), Exchange()
    outputs = [process_file(path, book, exchange, args.today) for path in args.files]
    print("\n\n".join(outputs))


def process_file(path: Path, book: OrderBook, exchange: Exchange, today: date) -> str:
    """Add each order (plain orders to the book, futures to the exchange), then render
    the matches and resulting book for everything the file touched."""
    matches: dict[str | None, list[Match]] = {}  # keyed by contract; None is the plain book
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        order = parse_order(json.loads(line, parse_float=Decimal))
        found = book.add(order) if order.contract is None else exchange.add(order, today)
        matches.setdefault(order.contract, []).extend(found)

    snapshots = {contract.ticker: snapshot for contract, snapshot in exchange.snapshots()}
    blocks = []
    for ticker, found in matches.items():
        book_text = render_book(book.snapshot()) if ticker is None else render_contract(ticker, snapshots[ticker])
        match_text = "\n".join(render_match(match) for match in found)
        blocks.append(f"{match_text}\n\n{book_text}" if match_text else book_text)
    return "\n\n".join(blocks)


if __name__ == "__main__":
    main()
