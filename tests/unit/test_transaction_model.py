from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.models.base import Base
from finance_planner.models.transaction import Transaction


@pytest.fixture
async def session() -> AsyncSession:
    """In-memory SQLite на каждый тест — быстро и изолированно."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s

    await engine.dispose()


@pytest.mark.asyncio
async def test_transaction_roundtrip(session: AsyncSession) -> None:
    tx = Transaction(
        amount=Decimal("123.45"),
        kind="expense",
        category="food",
        account="cash",
        occurred_on=date(2021, 1, 1),
        comment=None,
    )
    session.add(tx)
    await session.commit()

    result = await session.execute(select(Transaction))
    saved = result.scalar_one()

    assert saved.id is not None
    assert saved.amount == Decimal("123.45")
    assert saved.kind == "expense"
    assert saved.category == "food"
    assert saved.account == "cash"
    assert saved.occurred_on == date(2021,1, 1)
    assert saved.comment is None
    assert saved.created_at is not None
