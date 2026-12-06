from bisect import insort
from collections import deque
from dataclasses import replace
from datetime import date
from decimal import Decimal

from src.domain.errors import ContractExpiredError, InvalidOrderError
from src.domain.models import Contract, Match, Order, Side, Snapshot, parse_contract


class OrderBook:
    """Orders for one instrument, kept as a FIFO queue per price level.

    Prices per side are stored ascending; bids are read from the end, asks from the start.
    """

    def __init__(self) -> None:
        self._levels: dict[Side, dict[Decimal, deque[Order]]] = {Side.BUY: {}, Side.SELL: {}}
        self._prices: dict[Side, list[Decimal]] = {Side.BUY: [], Side.SELL: []}

    def add(self, order: Order) -> list[Match]:
        """Match against the best opposite prices, oldest order first; any remainder rests."""
        opposite = Side.SELL if order.side is Side.BUY else Side.BUY
        best_idx = -1 if opposite is Side.BUY else 0
        matches = []
        while order.quantity > 0 and self._prices[opposite]:
            price = self._prices[opposite][best_idx]
            queue = self._levels[opposite][price]
            resting = queue[0]
            buy, sell = (order, resting) if order.side is Side.BUY else (resting, order)
            if buy.price < sell.price:
                break

            matches.append(Match(buy, sell))
            filled = min(order.quantity, resting.quantity)
            order = replace(order, quantity=order.quantity - filled)
            if resting.quantity > filled:
                queue[0] = replace(resting, quantity=resting.quantity - filled)
                continue
            queue.popleft()
            if not queue:
                del self._levels[opposite][price]
                self._prices[opposite].pop(best_idx)

        if order.quantity > 0:
            self._rest(order)
        return matches

    def _rest(self, order: Order) -> None:
        levels = self._levels[order.side]
        if order.price not in levels:
            levels[order.price] = deque()
            insort(self._prices[order.side], order.price)
        levels[order.price].append(order)

    def snapshot(self) -> Snapshot:
        """Total quantity per price level for each side, best price first."""
        result: Snapshot = {}
        for side in Side:
            prices = reversed(self._prices[side]) if side is Side.BUY else self._prices[side]
            levels = []
            for price in prices:
                levels.append((price, sum(o.quantity for o in self._levels[side][price])))
            result[side] = levels
        return result


class Exchange:
    """One OrderBook per futures contract; orders only match within their own contract."""

    def __init__(self) -> None:
        self._books: dict[Contract, OrderBook] = {}

    def add(self, order: Order, today: date) -> list[Match]:
        """Raises InvalidOrderError without a contract, ContractExpiredError once expired."""
        if order.contract is None:
            raise InvalidOrderError("order has no contract")
        contract = parse_contract(order.contract, today)
        if today > contract.expiry:
            raise ContractExpiredError(f"{contract.ticker} expired on {contract.expiry}")
        return self._books.setdefault(contract, OrderBook()).add(order)

    def snapshots(self, expiring_by: date | None = None) -> list[tuple[Contract, Snapshot]]:
        """Book snapshots sorted by expiry, optionally only those expiring on or before a date."""
        books = [
            item for item in self._books.items()
            if expiring_by is None or item[0].expiry <= expiring_by
        ]
        return [(c, b.snapshot()) for c, b in sorted(books, key=lambda item: item[0].expiry)]

    def expire(self, today: date) -> list[Contract]:
        """Remove books whose contract expired before today; returns the removed contracts."""
        expired = [contract for contract in self._books if contract.expiry < today]
        for contract in expired:
            del self._books[contract]
        return expired
