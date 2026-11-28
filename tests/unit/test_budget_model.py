from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.models.base import Base
from finance_planner.models.budget import Budget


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


def _budget(**overrides) -> Budget:
    defaults = {
        "category": "food",
        "month": date(2025, 1, 1),
        "amount": Decimal("500.00"),
    }
    return Budget(**{**defaults, **overrides})


@pytest.mark.asyncio
async def test_budget_roundtrip(session: AsyncSession) -> None:
    budget = _budget()
    session.add(budget)
    await session.commit()

    result = await session.execute(select(Budget))
    saved = result.scalar_one()
    assert saved.id is not None
    assert saved.category == "food"
    assert saved.month == date(2025, 1, 1)
    assert saved.amount == Decimal("500.00")
    assert saved.created_at is not None


@pytest.mark.asyncio
async def test_budget_duplicate_raises_integrity_error(session: AsyncSession) -> None:
    session.add(_budget())                          # первый — ок
    await session.commit()

    session.add(_budget())                          # второй — дубликат
    with pytest.raises(IntegrityError):             # ← ждём ошибку от commit
        await session.commit()



@pytest.mark.asyncio
async def test_budget_same_category_different_month_ok(session: AsyncSession) -> None:
    session.add(_budget(month=date(2025, 1, 1), category="food"))
    await session.commit()
    session.add(_budget(month=date(2025, 2, 1), category="food"))
    await session.commit()

    result = await session.execute(select(Budget))
    all_budgets = result.scalars().all()
    assert len(all_budgets) == 2
