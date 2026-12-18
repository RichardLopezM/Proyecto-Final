# src/orders_platform/domain/events.py
from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class DomainEvent:
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC), kw_only=True)


@dataclass(frozen=True, slots=True)
class OrderCreated(DomainEvent):
    order_id: int
    customer_id: int
    product_sku: str
    total_amount: float