from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from orders_platform.infrastructure.deps import (
    get_shared_memory_state,
    get_sql_engine,
)
from orders_platform.infrastructure.main import create_app
from orders_platform.infrastructure.settings import PlatformSettings, get_settings

TOKEN = "e2e-enterprise-bearer-token-32-chars-min"


@pytest.mark.parametrize("backend", ["memory", "sql"])
def test_e2e_orders_api_flow(
    backend: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_settings.cache_clear()
    get_shared_memory_state.cache_clear()
    get_sql_engine.cache_clear()

    db_url = f"sqlite:///{tmp_path / 'e2e_migrated.db'}" if backend == "sql" else "sqlite:///:memory:"
    if backend == "sql":
        monkeypatch.setenv("ORDERS_DATABASE_URL", db_url)
        cfg_alembic = Config("alembic.ini")
        cfg_alembic.set_main_option("sqlalchemy.url", db_url)
        command.upgrade(cfg_alembic, "head")

    settings = PlatformSettings(
        env="development",
        backend=backend,  # type: ignore[arg-type]
        api_token=TOKEN,  # type: ignore[arg-type]
        database_url=db_url,  # type: ignore[arg-type]
        allowed_hosts=["testserver"],
    )
    app = create_app(settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    headers = {"Authorization": f"Bearer {TOKEN}"}

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        res_post = client.post(
            "/orders",
            json={"product_sku": "kbd-pro", "quantity": 2, "unit_price": 175.0, "customer_id": 15},
            headers=headers,
        )
        assert res_post.status_code == 201, res_post.text
        created = res_post.json()
        assert created["reference_code"] == "ORD-000001"
        assert created["total_formatted"] == "$350.00 USD"

        res_get = client.get("/orders/1", params={"customer_id": 15}, headers=headers)
        assert res_get.status_code == 200
        assert res_get.json()["product_sku"] == "KBD-PRO"

        assert client.get("/orders/1", params={"customer_id": 99},
                          headers=headers).status_code == 404

    if backend == "sql":
        get_sql_engine(db_url).dispose()
    get_settings.cache_clear()
    get_shared_memory_state.cache_clear()
    get_sql_engine.cache_clear()