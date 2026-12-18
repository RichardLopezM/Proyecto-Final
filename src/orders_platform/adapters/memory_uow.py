# src/orders_platform/adapters/memory_uow.py
from copy import deepcopy
from types import TracebackType
from typing import Self

from orders_platform.application.ports import OrderGatewayPort
from orders_platform.domain.entities import Order
from orders_platform.domain.events import DomainEvent


class InMemoryOrderGateway:
    def __init__(self, store: dict[int, Order], next_id: list[int]) -> None:
        self._store = store
        self._next_id = next_id

    def add(self, order: Order) -> Order:
        clone = deepcopy(order)
        if clone.id is None:
            clone.id = self._next_id[0]
            self._next_id[0] += 1
        self._store[clone.id] = clone
        order.id = clone.id
        return clone

    def get_by_id(self, order_id: int, customer_id: int) -> Order | None:
        found = self._store.get(order_id)
        if found is None or found.customer_id != customer_id:
            return None
        return deepcopy(found)


class InMemoryUnitOfWork:
    def __init__(
        self,
        shared_store: dict[int, Order] | None = None,
        shared_seq: list[int] | None = None,
    ) -> None:
        self._shared_store: dict[int, Order] = shared_store if shared_store is not None else {}
        self._shared_seq: list[int] = shared_seq if shared_seq is not None else [1]
        self._staged_store: dict[int, Order] = {}
        self._staged_seq: list[int] = [1]
        self._pending_events: list[DomainEvent] = []
        self._committed_events: list[DomainEvent] = []
        self.orders: OrderGatewayPort = InMemoryOrderGateway(self._staged_store, self._staged_seq)

    def __enter__(self) -> Self:
        self._staged_store = deepcopy(self._shared_store)
        self._staged_seq = list(self._shared_seq)
        self._pending_events.clear()
        self._committed_events.clear()
        self.orders = InMemoryOrderGateway(self._staged_store, self._staged_seq)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            self.rollback()

    def register_events(self, events: list[DomainEvent]) -> None:
        self._pending_events.extend(events)

    def commit(self) -> None:
        self._shared_store.clear()
        self._shared_store.update(deepcopy(self._staged_store))
        self._shared_seq[0] = self._staged_seq[0]
        self._committed_events = list(self._pending_events)
        self._pending_events.clear()

    def rollback(self) -> None:
        self._staged_store.clear()
        self._pending_events.clear()

    def collect_events(self) -> list[DomainEvent]:
        events = list(self._committed_events)
        self._committed_events.clear()
        return events