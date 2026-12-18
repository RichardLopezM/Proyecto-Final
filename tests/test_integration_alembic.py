from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_alembic_upgrade_and_downgrade_lifecycle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "alembic_integration.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("ORDERS_DATABASE_URL", db_url)

    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    # 1. Aplicar migraciones hasta head
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url)
    inspector = inspect(engine)
    assert "orders" in inspector.get_table_names()
    columns = {col["name"] for col in inspector.get_columns("orders")}
    assert ({"id", "product_sku", "quantity", "unit_price", "status", "customer_id", "created_at"}
            <= columns)
    engine.dispose()

    # 2. Revertir migraciones hasta base
    command.downgrade(alembic_cfg, "base")

    engine_after = create_engine(db_url)
    assert "orders" not in inspect(engine_after).get_table_names()
    engine_after.dispose()