"""In-memory order store, keyed by order_id."""

from .models import Order


class OrderStore:
    def __init__(self):
        self._orders: dict[str, Order] = {}

    def upsert(self, order: Order) -> bool:
        """Insert the order, or replace the stored one with the same order_id.

        Returns True if a new order was created, False if one was replaced.
        A replaced order keeps its original position in iteration order.
        """
        created = order.order_id not in self._orders
        self._orders[order.order_id] = order
        return created

    def get(self, order_id):
        return self._orders.get(order_id)

    def all(self) -> list[Order]:
        return list(self._orders.values())

    def __len__(self):
        return len(self._orders)
