import calendar
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, TypeAlias
from uuid import UUID, uuid4

from src.domain.errors import InvalidOrderError

MONTH_CODES = "FGHJKMNQUVXZ"
TICKER_PATTERN = re.compile(rf"[A-Z]+([{MONTH_CODES}])(\d) Comdty")


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

    def __str__(self) -> str:
        return self.value


Snapshot: TypeAlias = dict[Side, list[tuple[Decimal, int]]]


@dataclass(frozen=True)
class Order:
    side: Side
    price: Decimal
    quantity: int
    contract: str | None = None
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class Match:
    """Both orders as they were just before the match."""

    buy: Order
    sell: Order


@dataclass(frozen=True)
class Contract:
    ticker: str
    expiry: date


def parse_contract(ticker: str, today: date) -> Contract:
    """Parse e.g. "GCQ6 Comdty"; the year is the first one >= today's ending in the digit.

    Expiry is the last day of the month. Raises InvalidOrderError on a malformed ticker.
    """
    found = TICKER_PATTERN.fullmatch(ticker)
    if found is None:
        raise InvalidOrderError(f"invalid contract ticker: {ticker!r}")
    month = MONTH_CODES.index(found.group(1)) + 1
    year = today.year + (int(found.group(2)) - today.year) % 10
    last_day = calendar.monthrange(year, month)[1]
    return Contract(ticker, date(year, month, last_day))


def parse_order(data: Mapping[str, Any]) -> Order:
    """Build an order from raw input; raises InvalidOrderError on bad fields."""
    return Order(
        side=_parse_side(data.get("type")),
        price=_parse_price(data.get("price")),
        quantity=_parse_quantity(data.get("quantity")),
        contract=_parse_contract(data.get("contract")),
    )


def _parse_side(value: object) -> Side:
    try:
        return Side(value)
    except ValueError:
        raise InvalidOrderError(f"invalid order type: {value!r}") from None


def _parse_price(value: object) -> Decimal:
    """Accepts int, str or Decimal; floats are rejected as inexact, bools as non-numeric."""
    if isinstance(value, (int, str, Decimal)) and not isinstance(value, bool):
        try:
            price = Decimal(value)
        except InvalidOperation:
            pass
        else:
            if price.is_finite() and price > 0:
                return price
    raise InvalidOrderError(f"price must be a positive int, str or Decimal: {value!r}")


def _parse_quantity(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    raise InvalidOrderError(f"quantity must be a positive integer: {value!r}")


def _parse_contract(value: object) -> str | None:
    if value is None or isinstance(value, str):
        return value
    raise InvalidOrderError(f"contract must be a string: {value!r}")
