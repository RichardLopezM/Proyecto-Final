# src/orders_platform/application/create_order.py
from dataclasses import dataclass
from typing import TypeVar

from orders_platform.application.event_bus import ApplicationEventBus
from orders_platform.application.ports import OrderPresenterPort, UnitOfWorkPort
from orders_platform.domain.entities import Order, OrderStatus

TViewModel = TypeVar("TViewModel")


@dataclass(frozen=True, slots=True)
class CreateOrderInput:
    product_sku: str
    quantity: int
    unit_price: float
    customer_id: int


@dataclass(frozen=True, slots=True)
class CreateOrderOutput:
    order_id: int
    product_sku: str
    quantity: int
    unit_price: float
    total_amount: float
    status: OrderStatus
    customer_id: int
    created_at_iso: str


@dataclass
class CreateOrderInteractor[TViewModel]:
    uow: UnitOfWorkPort
    event_bus: ApplicationEventBus
    presenter: OrderPresenterPort[TViewModel]

    def execute(self, command: CreateOrderInput) -> TViewModel:
        with self.uow:
            order = Order(
                product_sku=command.product_sku,
                quantity=command.quantity,
                unit_price=command.unit_price,
                customer_id=command.customer_id,
            )
            saved = self.uow.orders.add(order)
            saved.mark_as_created()
            self.uow.register_events(saved.pull_events())
            self.uow.commit()
            events = self.uow.collect_events()

        self.event_bus.publish_all(events)

        assert saved.id is not None
        return self.presenter.present_created(
            CreateOrderOutput(
                order_id=saved.id,
                product_sku=saved.product_sku,
                quantity=saved.quantity,
                unit_price=saved.unit_price,
                total_amount=saved.total_amount,
                status=saved.status,
                customer_id=saved.customer_id,
                created_at_iso=saved.created_at.isoformat(),
            )
        )