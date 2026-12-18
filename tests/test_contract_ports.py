import pytest

from orders_platform.adapters.presenters import JsonOrderPresenter
from orders_platform.application.create_order import CreateOrderInput, CreateOrderInteractor
from orders_platform.application.event_bus import ApplicationEventBus
from orders_platform.application.get_order import GetOrderByIdInteractor, GetOrderInput
from orders_platform.application.ports import UnitOfWorkPort
from orders_platform.domain.entities import Order, OrderNotFoundError
from orders_platform.domain.events import OrderCreated


def test_uow_contract_rollback_and_isolation(uow: UnitOfWorkPort) -> None:
    with pytest.raises(RuntimeError), uow:
        uow.orders.add(Order(product_sku="cpu-i9", quantity=1, unit_price=500.0, customer_id=1))
        raise RuntimeError("Fallo simulado antes de commit")

    with uow:
        assert uow.orders.get_by_id(1, customer_id=1) is None


def test_use_cases_contract_across_adapters(uow: UnitOfWorkPort) -> None:
    events: list[OrderCreated] = []
    bus = ApplicationEventBus()
    bus.subscribe(OrderCreated, events.append)
    presenter = JsonOrderPresenter()

    creator = CreateOrderInteractor(uow=uow, event_bus=bus, presenter=presenter)
    getter = GetOrderByIdInteractor(uow=uow, presenter=presenter)

    created = creator.execute(
        CreateOrderInput(product_sku="gpu-5080", quantity=2, unit_price=1100.0, customer_id=42)
    )
    assert created.reference_code == "ORD-000001"
    assert created.total_formatted == "$2,200.00 USD"
    assert len(events) == 1

    fetched = getter.execute(GetOrderInput(order_id=1, customer_id=42))
    assert fetched.order_id == 1

    with pytest.raises(OrderNotFoundError):
        getter.execute(GetOrderInput(order_id=1, customer_id=999))