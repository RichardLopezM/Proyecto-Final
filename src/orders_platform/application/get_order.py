# src/orders_platform/application/get_order.py
from dataclasses import dataclass
from typing import TypeVar

from orders_platform.application.ports import OrderPresenterPort, UnitOfWorkPort
from orders_platform.domain.entities import OrderNotFoundError, OrderStatus

TViewModel = TypeVar("TViewModel")


@dataclass(frozen=True, slots=True)
class GetOrderInput:
    order_id: int
    customer_id: int


@dataclass(frozen=True, slots=True)
class OrderDetailOutput:
    order_id: int
    product_sku: str
    quantity: int
    unit_price: float
    total_amount: float
    status: OrderStatus
    customer_id: int
    created_at_iso: str


@dataclass
class GetOrderByIdInteractor[TViewModel]:
    uow: UnitOfWorkPort
    presenter: OrderPresenterPort[TViewModel]

    def execute(self, query: GetOrderInput) -> TViewModel:
        if query.order_id <= 0 or query.customer_id <= 0:
            raise OrderNotFoundError("Identificador de orden o cliente inválido.")

        with self.uow:
            order = self.uow.orders.get_by_id(
                order_id=query.order_id,
                customer_id=query.customer_id,
            )

        if order is None or order.id is None:
            raise OrderNotFoundError(
                f"Orden {query.order_id} no encontrada para el cliente {query.customer_id}."
            )

        return self.presenter.present_detail(
            OrderDetailOutput(
                order_id=order.id,
                product_sku=order.product_sku,
                quantity=order.quantity,
                unit_price=order.unit_price,
                total_amount=order.total_amount,
                status=order.status,
                customer_id=order.customer_id,
                created_at_iso=order.created_at.isoformat(),
            )
        )