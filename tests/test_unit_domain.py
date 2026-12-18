import pytest

from orders_platform.domain.entities import DomainError, Order, OrderStatus
from orders_platform.domain.events import OrderCreated


def test_order_normalizes_sku_and_computes_total() -> None:
    order = Order(product_sku="  nvme-2tb ", quantity=3, unit_price=140.5, customer_id=10)
    assert order.product_sku == "NVME-2TB"
    assert order.total_amount == 421.5
    assert order.status == OrderStatus.CREATED


@pytest.mark.parametrize(
    ("sku", "qty", "price", "cid"),
    [
        ("ab", 1, 10.0, 1),
        ("valid", 0, 10.0, 1),
        ("valid", 1, -5.0, 1),
        ("valid", 1, 10.0, 0),
    ],
)
def test_order_rejects_invalid_invariants(sku: str, qty: int, price: float, cid: int) -> None:
    with pytest.raises(DomainError):
        Order(product_sku=sku, quantity=qty, unit_price=price, customer_id=cid)


def test_order_emits_order_created_only_when_persisted() -> None:
    order = Order(product_sku="ram-32g", quantity=2, unit_price=85.0, customer_id=7)
    with pytest.raises(DomainError, match="ID persistido"):
        order.mark_as_created()

    order.id = 99
    order.mark_as_created()
    events = order.pull_events()
    assert len(events) == 1
    assert isinstance(events[0], OrderCreated)
    assert events[0].order_id == 99
    assert order.pull_events() == []