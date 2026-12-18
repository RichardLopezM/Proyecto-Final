# src/orders_platform/domain/entities.py
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from orders_platform.domain.events import DomainEvent, OrderCreated


class DomainError(Exception):
    """Excepción base de reglas de negocio del dominio."""


class OrderNotFoundError(DomainError):
    """La orden no existe o no pertenece al cliente solicitante."""


class OrderStatus(StrEnum):
    CREATED = "created"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass
class Order:
    product_sku: str
    quantity: int
    unit_price: float
    customer_id: int
    status: OrderStatus = OrderStatus.CREATED
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    _events: list[DomainEvent] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        clean_sku = self.product_sku.strip()
        if len(clean_sku) < 3:
            raise DomainError("El SKU del producto debe tener al menos 3 caracteres.")
        self.product_sku = clean_sku.upper()

        if self.quantity <= 0:
            raise DomainError("La cantidad debe ser mayor a cero.")
        if self.unit_price <= 0:
            raise DomainError("El precio unitario debe ser mayor a cero.")
        if self.customer_id <= 0:
            raise DomainError("El customer_id debe ser positivo.")

    @property
    def total_amount(self) -> float:
        return round(self.quantity * self.unit_price, 2)

    def mark_as_created(self) -> None:
        if self.id is None:
            raise DomainError("No se puede emitir OrderCreated sin un ID persistido.")
        self._events.append(
            OrderCreated(
                order_id=self.id,
                customer_id=self.customer_id,
                product_sku=self.product_sku,
                total_amount=self.total_amount,
            )
        )

    def pull_events(self) -> list[DomainEvent]:
        pending = list(self._events)
        self._events.clear()
        return pending