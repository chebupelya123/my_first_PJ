from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.models.base import Base
from finance_planner.schemas.transaction import TransactionCreate, TransactionRead
from finance_planner.services.exceptions import TransactionNotFoundError
from finance_planner.services.transaction_service import TransactionService


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


def _payload() -> TransactionCreate:
    return TransactionCreate(
        amount=Decimal("123.45"),
        kind="expense",
        category="food",
        comment=None,
        account="card",
        occurred_on=date(2021, 1, 1),
    )


@pytest.mark.asyncio
async def test_service_create_returns_read_model(session: AsyncSession) -> None:
    service = TransactionService(session)
    result = await service.create(_payload())
    assert isinstance(result, TransactionRead)
    assert result.id is not None
    assert result.amount == Decimal("123.45")
    assert result.kind == "expense"
    assert result.category == "food"
    assert result.created_at is not None


@pytest.mark.asyncio
async def test_service_get_existing(session: AsyncSession) -> None:
    service = TransactionService(session)
    created = await service.create(_payload())
    fetched = await service.get(created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.amount == created.amount


@pytest.mark.asyncio
async def test_service_get_missing_returns_none(session: AsyncSession) -> None:
    service = TransactionService(session)
    assert await service.get(999) is None



# TODO 6: тест update меняет поля
@pytest.mark.asyncio
async def test_service_update_changes_fields(session: AsyncSession) -> None:
    service = TransactionService(session)
    created = await service.create(_payload())

    new_payload = _payload()
    new_payload = new_payload.model_copy(update={"amount": Decimal("999.99"), "category": "rent"})

    updated = await service.update(created.id, new_payload)
    assert updated.id == created.id
    assert updated.amount == Decimal("999.99")
    assert updated.category == "rent"



# TODO 7: тест update несуществующей → TransactionNotFoundError
@pytest.mark.asyncio
async def test_service_update_missing_raises(session: AsyncSession) -> None:
    service = TransactionService(session)
    with pytest.raises(TransactionNotFoundError):
        await service.update(999, _payload())



# TODO 8: тест delete удаляет запись
@pytest.mark.asyncio
async def test_service_delete_removes_record(session: AsyncSession) -> None:
    service = TransactionService(session)
    created = await service.create(_payload())

    await service.delete(created.id)
    assert await service.get(created.id) is None



# TODO 9: тест delete несуществующей → TransactionNotFoundError
@pytest.mark.asyncio
async def test_service_delete_missing_raises(session: AsyncSession) -> None:
    service = TransactionService(session)
    with pytest.raises(TransactionNotFoundError):
        await service.delete(999)

