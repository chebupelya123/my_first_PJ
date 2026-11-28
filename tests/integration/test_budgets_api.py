from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.api.dependencies import get_session
from finance_planner.main import app
from finance_planner.models.base import Base


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """HTTP-клиент с in-memory БД, подменённой через dependency_overrides."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        async with factory() as s:
            yield s

    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()
    await engine.dispose()


def _payload() -> dict:
    return {
        "category": "food",
        "month": "2025-01-01",   # ← первое число, ISO-формат
        "amount": "123.45",
    }


@pytest.mark.asyncio
async def test_create_budgets(client: AsyncClient) -> None:
    response = await client.post("/budgets", json=_payload())
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["amount"] == "123.45"


@pytest.mark.asyncio
async def test_get_budgets(client: AsyncClient) -> None:
    created = (await client.post("/budgets", json=_payload())).json()

    response = await client.get(f"/budgets/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["amount"] == "123.45"


@pytest.mark.asyncio
async def test_get_missing_returns_404(client: AsyncClient) -> None:
    response = await client.get("/budgets/999")
    assert response.status_code == 404
    assert "999" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_budget(client: AsyncClient) -> None:
    created = (await client.post("/budgets", json=_payload())).json()

    new_payload = _payload() | {"amount": "999.99", "category": "rent"}
    response = await client.put(f"/budgets/{created['id']}", json=new_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == "999.99"
    assert data["category"] == "rent"


@pytest.mark.asyncio
async def test_update_missing_returns_404(client: AsyncClient) -> None:
    response = await client.put("/budgets/999", json=_payload())
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_budget(client: AsyncClient) -> None:
    created = (await client.post("/budgets", json=_payload())).json()
    response = await client.delete(f"/budgets/{created['id']}")
    assert response.status_code == 204

    follow_up = (await client.get(f"/budgets/{created['id']}"))
    assert follow_up.status_code == 404


@pytest.mark.asyncio
async def test_list_budget(client: AsyncClient) -> None:
    await client.post("/budgets", json=_payload())
    await client.post("/budgets", json=_payload() | {"month": "2025-02-01"})
    response = await client.get("/budgets")
    assert response.status_code == 200
    assert len(response.json()) == 2

@pytest.mark.asyncio
async def test_create_duplicate_returns_409(client: AsyncClient) -> None:
    first = await client.post("/budgets", json=_payload())
    assert first.status_code == 201
    second = await client.post("/budgets", json=_payload())
    assert second.status_code == 409
    assert "already exists" in second.json()["detail"]

