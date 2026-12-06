# Order Book

A simplified commodities order book implmentation in Python (3.10+), built in three stages. The application uses only the standard library; tests use `pytest`.

## Run

From the project root (this folder):

```bash
python orderbook.py samples/orders.jsonl samples/crossing_order.jsonl samples/futures.jsonl --today 2026-01-01
python -m pytest tests/
```

`orderbook.py` reads one or more [JSON Lines](https://jsonlines.org) files (one order per line) against the same book, printing each file's matches and touched books. `--today` sets the reference date for futures expiry and defaults to today.

## Stages

Each stage has a sample file in `samples/`: `orders.jsonl` (Stage 1), `crossing_order.jsonl` (Stage 2) and `futures.jsonl` (Stage 3).

- **Stage 1 (Basic order book):** Validated orders are grouped by price level—bids highest first, asks lowest first—and rendered as `BUY ORDERS:` / `SELL ORDERS:`.
- **Stage 2 (Order matching):** `OrderBook.add(order)` crosses against the opposite side before resting any remainder, returning a `Match` per fill (`Match: BUY 5@102 with SELL 1@102`):
  ```
  while order has quantity left and opposite side has orders:
      take the best opposite price level, and the oldest order in it
      stop if the prices don't cross (buy price < sell price)
      record Match(buy, sell)                   # both orders as they were before this fill
      reduce both orders by min(quantity)
      remove the resting order if 0, and its price level if empty
  rest any remaining quantity in the book
  ```
- **Stage 3 (Futures contracts):** Orders with a ticker like `GCQ6 Comdty` (product `GC`, month code `Q`, year digit `6`) are routed to separate per-contract books in `Exchange`. Contracts never match across expiries, can be filtered with `snapshots(expiring_by=...)`, reject orders once expired (`ContractExpiredError`), and are cleared with `expire(today)`.

## Modules

`orderbook.py` wires everything together and is the only module that prints. `engine` and `presentation` depend only on `domain`, never on each other.

| Module | Contents |
|---|---|
| `src/domain/models.py` | Data types and parsing |
| `src/domain/errors.py` | `InvalidOrderError`, `ContractExpiredError` |
| `src/engine/book.py` | `OrderBook` (matching) and `Exchange` (a book per contract) |
| `src/presentation/render.py` | Text output |
| `orderbook.py` | Command line |

### Main interfaces

```python
parse_order(data: Mapping[str, Any]) -> Order
parse_contract(ticker: str, today: date) -> Contract

OrderBook.add(order: Order) -> list[Match]
OrderBook.snapshot() -> Snapshot                     # {Side: [(price, total_qty), ...]}, best price first

Exchange.add(order: Order, today: date) -> list[Match]
Exchange.snapshots(expiring_by: date | None = None) -> list[tuple[Contract, Snapshot]]
Exchange.expire(today: date) -> list[Contract]
```

### OrderBook data structure

```
_prices[BUY]  = [101, 102]             ascending; best bid = last item
_levels[BUY]  = {102: deque[o1, o4],   FIFO queue per price: oldest order first
                 101: deque[o3]}
_prices[SELL] = [103, 104]             ascending; best ask = first item
_levels[SELL] = {103: deque[o2], 104: deque[o5]}
```

- Adding an order at an existing price is O(1); a new price uses `bisect.insort`, O(levels).
- Removing an empty best bid level is O(1) (`pop(-1)`); an empty best ask level is O(levels) (`pop(0)`).
- Partly filled orders are replaced in place with `dataclasses.replace`, preserving queue position and `id`.

## Assumptions

- Prices may be `int`, `str`, or `Decimal`. `float` is rejected as inexact; decimal JSON prices (e.g. `102.50`) are parsed directly as `Decimal`. Quantities must be positive integers.
- Each order gets a `uuid4` ID; time priority comes from queue order, not IDs.
- Only sides with orders are shown; an empty book prints `No open orders.`.
- Tickers encode only a month and single year digit: the year is the first on or after `today`'s year ending in that digit, and expiry is the last day of that month.
- The sample run uses `--today 2026-01-01`; otherwise the sample `GCM6` contract (June 2026) would already have expired.
- Orders with a `contract` go to `Exchange`; orders without one go to a single plain `OrderBook`.

## Tests

```
tests/
  unit/          one component in isolation (models, book, render)
  integration/   parse → book/exchange → render, checked against expected sample output
  system/        orderbook.py run as a subprocess, stdout checked
  test_samples/  order files used only by the tests (samples/ in the root is for trying things out)
```

Packages are namespace packages (no `__init__.py`), with imports starting from `src.`—use `python -m pytest tests/` so the project root is on `sys.path` (bare `pytest` does not add it). Code and testing conventions live in `AGENTS.md`.
