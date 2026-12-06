class OrderBookError(Exception):
    pass


class InvalidOrderError(OrderBookError):
    pass


class ContractExpiredError(OrderBookError):
    pass
