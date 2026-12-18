# src/orders_platform/adapters/sql_uow.py
from datetime import datetime
from types import TracebackType
from typing import Self

from sqlalchemy import DateTime, Float, Integer, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from orders_platform.application.ports import OrderGatewayPort
from orders_platform.domain.entities import Order, OrderStatus
from orders_platform.domain.events import DomainEvent


class Base(DeclarativeBase):
    pass


class OrderRecord(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_sku: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    customer_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SqlAlchemyOrderGateway:
    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _to_entity(row: OrderRecord) -> Order:
        return Order(
            id=row.id,
            product_sku=row.product_sku,
            quantity=row.quantity,
            unit_price=row.unit_price,
            status=OrderStatus(row.status),
            customer_id=row.customer_id,
            created_at=row.created_at,
        )

    def add(self, order: Order) -> Order:
        row = OrderRecord(
            product_sku=order.product_sku,
            quantity=order.quantity,
            unit_price=order.unit_price,
            status=str(order.status.value),
            customer_id=order.customer_id,
            created_at=order.created_at,
        )
        self._session.add(row)
        self._session.flush()
        order.id = row.id
        return self._to_entity(row)

    def get_by_id(self, order_id: int, customer_id: int) -> Order | None:
        stmt = select(OrderRecord).where(
            OrderRecord.id == order_id,
            OrderRecord.customer_id == customer_id,
        )
        row = self._session.scalar(stmt)
        return self._to_entity(row) if row is not None else None


class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None
        self._pending_events: list[DomainEvent] = []
        self._committed_events: list[DomainEvent] = []
        self.orders: OrderGatewayPort

    def __enter__(self) -> Self:
        self._session = self._session_factory()
        self._pending_events.clear()
        self._committed_events.clear()
        self.orders = SqlAlchemyOrderGateway(self._session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._session is None:
            return
        try:
            if exc_type is not None:
                self.rollback()
        finally:
            self._session.close()
            self._session = None

    def register_events(self, events: list[DomainEvent]) -> None:
        self._pending_events.extend(events)

    def commit(self) -> None:
        if self._session is None:
            raise RuntimeError("UnitOfWork no inicializada.")
        self._session.commit()
        self._committed_events = list(self._pending_events)
        self._pending_events.clear()

    def rollback(self) -> None:
        if self._session is not None:
            self._session.rollback()
        self._pending_events.clear()

    def collect_events(self) -> list[DomainEvent]:
        events = list(self._committed_events)
        self._committed_events.clear()
        return events