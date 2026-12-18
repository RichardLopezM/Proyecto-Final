# src/orders_platform/infrastructure/deps.py
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from orders_platform.adapters.memory_uow import InMemoryUnitOfWork
from orders_platform.adapters.presenters import JsonOrderPresenter, OrderHttpViewModel
from orders_platform.adapters.sql_uow import SqlAlchemyUnitOfWork
from orders_platform.application.create_order import CreateOrderInteractor
from orders_platform.application.event_bus import ApplicationEventBus
from orders_platform.application.get_order import GetOrderByIdInteractor
from orders_platform.application.ports import UnitOfWorkPort
from orders_platform.domain.entities import Order
from orders_platform.domain.events import OrderCreated
from orders_platform.infrastructure.settings import PlatformSettings, get_settings


@lru_cache(maxsize=1)
def get_shared_memory_state() -> tuple[dict[int, Order], list[int], list[OrderCreated]]:
    return {}, [1], []


@lru_cache(maxsize=1)
def get_sql_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


def get_uow(
    settings: Annotated[PlatformSettings, Depends(get_settings)],
) -> UnitOfWorkPort:
    if settings.backend == "memory":
        store, seq, _ = get_shared_memory_state()
        return InMemoryUnitOfWork(shared_store=store, shared_seq=seq)

    engine = get_sql_engine(settings.database_url.get_secret_value())
    factory: sessionmaker[Session] = sessionmaker(
        bind=engine, autocommit=False, autoflush=False
    )
    return SqlAlchemyUnitOfWork(session_factory=factory)


def get_event_bus() -> ApplicationEventBus:
    _, _, audit_log = get_shared_memory_state()
    bus = ApplicationEventBus()
    bus.subscribe(OrderCreated, audit_log.append)
    return bus


def get_create_order_interactor(
    uow: Annotated[UnitOfWorkPort, Depends(get_uow)],
    event_bus: Annotated[ApplicationEventBus, Depends(get_event_bus)],
) -> CreateOrderInteractor[OrderHttpViewModel]:
    return CreateOrderInteractor(
        uow=uow,
        event_bus=event_bus,
        presenter=JsonOrderPresenter(),
    )


def get_get_order_interactor(
    uow: Annotated[UnitOfWorkPort, Depends(get_uow)],
) -> GetOrderByIdInteractor[OrderHttpViewModel]:
    return GetOrderByIdInteractor(
        uow=uow,
        presenter=JsonOrderPresenter(),
    )