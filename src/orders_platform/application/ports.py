# src/orders_platform/application/ports.py
from types import TracebackType
from typing import TYPE_CHECKING, Protocol, Self, TypeVar

from orders_platform.domain.entities import Order
from orders_platform.domain.events import DomainEvent

if TYPE_CHECKING:
    from orders_platform.application.create_order import CreateOrderOutput
    from orders_platform.application.get_order import OrderDetailOutput

TViewModel = TypeVar("TViewModel", covariant=True)


class OrderGatewayPort(Protocol):
    def add(self, order: Order) -> Order: ...
    def get_by_id(self, order_id: int, customer_id: int) -> Order | None: ...


class UnitOfWorkPort(Protocol):
    orders: OrderGatewayPort

    def __enter__(self) -> Self: ...
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...
    def register_events(self, events: list[DomainEvent]) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def collect_events(self) -> list[DomainEvent]: ...


class OrderPresenterPort(Protocol[TViewModel]):
    def present_created(self, output: "CreateOrderOutput") -> TViewModel: ...
    def present_detail(self, output: "OrderDetailOutput") -> TViewModel: ...