from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.api.dependencies import get_session
from finance_planner.main import app
from finance_planner.models.base import Base


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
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
async def test_unlock_wrong_password(client: AsyncClient) -> None:
    await client.post("/vault/unlock", json={"master_password": "correct"})
    response = await client.post("/vault/unlock", json={"master_password": "wrong-password"})
    assert response.status_code == 401
    assert "Invalid" in response.json()["detail"] or "password" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_create_secret_and_reveal(client: AsyncClient) -> None:
    master = "my-master"
    create_resp = await client.post("/vault/secrets", json={          # ← /vault/secrets
        "label": "gmail",
        "value": "super-secret-password",
        "master_password": master,
    })
    assert create_resp.status_code == 201
    secret_id = create_resp.json()["id"]
    assert create_resp.json()["label"] == "gmail"
    assert "value" not in create_resp.json()

    reveal_resp = await client.post(
        f"/vault/secrets/{secret_id}/reveal",
        json={"master_password": master},
    )
    assert reveal_resp.status_code == 200
    assert reveal_resp.json() == {"value": "super-secret-password"}


@pytest.mark.asyncio
async def test_reveal_wrong_password(client: AsyncClient) -> None:
    master = "my-master"
    create_resp = await client.post("/vault/secrets", json={
        "label": "gmail", "value": "secret", "master_password": master,
    })
    assert create_resp.status_code == 201
    secret_id = create_resp.json()["id"]

    response = await client.post(
        f"/vault/secrets/{secret_id}/reveal",
        json={"master_password": "wrong"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_secrets(client: AsyncClient) -> None:
    create_resp = await client.post("/vault/secrets", json={
        "label": "gmail", "value": "secret", "master_password": "master",
    })
    assert create_resp.status_code == 201
    response = await client.get("/vault/secrets")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert "value" not in response.json()[0]
    assert response.json()[0]["label"] == "gmail"
