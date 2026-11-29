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


@pytest.mark.asyncio
async def test_get_category(client: AsyncClient) -> None:
    for payload in [
        {"amount": "100.00", "kind": "expense", "category": "food",
         "comment": None, "account": "card", "occurred_on": "2025-01-15"},
        {"amount": "200.00", "kind": "expense", "category": "food",
         "comment": None, "account": "card", "occurred_on": "2025-01-20"},
        {"amount": "300.00", "kind": "expense", "category": "rent",
         "comment": None, "account": "card", "occurred_on": "2025-01-10"},
    ]:
        await client.post("/transactions", json=payload)

    response = await client.get("/analytics/by-category?start=2025-01-01&end=2025-01-31")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    by_cat = {row["category"]: row["total"] for row in data}
    assert by_cat["food"] == "300.00"
    assert by_cat["rent"] == "300.00"

@pytest.mark.asyncio
async def test_get_compare(client: AsyncClient) -> None:
    # Январь: food 300, rent 300. Февраль: food 500.
    for payload in [
        {"amount": "100.00", "kind": "expense", "category": "food",
         "comment": None, "account": "card", "occurred_on": "2025-01-15"},
        {"amount": "200.00", "kind": "expense", "category": "food",
         "comment": None, "account": "card", "occurred_on": "2025-01-20"},
        {"amount": "300.00", "kind": "expense", "category": "rent",
         "comment": None, "account": "card", "occurred_on": "2025-01-10"},
        {"amount": "500.00", "kind": "expense", "category": "food",
         "comment": None, "account": "card", "occurred_on": "2025-02-10"},
    ]:
        await client.post("/transactions", json=payload)

    response = await client.get(
        "/analytics/by-period"
        "?start_a=2025-01-01&end_a=2025-01-31"
        "&start_b=2025-02-01&end_b=2025-02-28"
    )
    assert response.status_code == 200
    data = response.json()
    by_cat = {row["category"]: (row["total_a"], row["total_b"]) for row in data}

    assert by_cat["food"] == ("300.00", "500.00")
    assert by_cat["rent"] == ("300.00", "0")

@pytest.mark.asyncio
async def test_by_balance(client: AsyncClient) -> None:
    for payload in [
        {"amount": "1000.00", "kind": "income", "category": "salary",
         "comment": None, "account": "card", "occurred_on": "2025-01-15"},
        {"amount": "400.00", "kind": "expense", "category": "food",
         "comment": None, "account": "card", "occurred_on": "2025-01-20"},
    ]:
        resp = await client.post("/transactions", json=payload)
        assert resp.status_code == 201, resp.json()

    response = await client.get(
        "/analytics/by-balance?start=2025-01-01&end=2025-01-31"
    )
    assert response.status_code == 200
    data = response.json()
    by_bal = {row["month"]: row["balance"] for row in data}
    assert by_bal["2025-01"] == "600.00"


@pytest.mark.asyncio
async def test_by_category_missing_param_returns_422(client: AsyncClient) -> None:
    response = await client.get("/analytics/by-category")
    assert response.status_code == 422

