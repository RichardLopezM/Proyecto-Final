from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from orders_platform.adapters.memory_uow import InMemoryUnitOfWork
from orders_platform.adapters.sql_uow import Base, SqlAlchemyUnitOfWork
from orders_platform.application.ports import UnitOfWorkPort


@pytest.fixture(params=["memory", "sql"])
def uow(request: pytest.FixtureRequest) -> Generator[UnitOfWorkPort, None, None]:
    if request.param == "memory":
        yield InMemoryUnitOfWork()
        return

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    try:
        yield SqlAlchemyUnitOfWork(session_factory=factory)
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()