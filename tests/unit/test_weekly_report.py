from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.models.base import Base
from finance_planner.models.transaction import Transaction
from finance_planner.services.report_service import WeeklyReportService


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


@pytest.mark.asyncio
async def test_weekly_report(session: AsyncSession) -> None:
    end = date(2025, 1, 15)

    # Текущая неделя (8–15 января): income 10000, food 500, rent 3000
    session.add(Transaction(
        amount=Decimal("10000.00"), kind="income", category="salary",
        comment=None, account="card", occurred_on=date(2025, 1, 10),
    ))
    session.add(Transaction(
        amount=Decimal("500.00"), kind="expense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 12),
    ))
    session.add(Transaction(
        amount=Decimal("3000.00"), kind="expense", category="rent",
        comment=None, account="card", occurred_on=date(2025, 1, 8),
    ))

    # Прошлая неделя (1–7 января): food 200 (для аномалии: 500 > 200*1.5=300)
    session.add(Transaction(
        amount=Decimal("200.00"), kind="expense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 5),
    ))

    await session.commit()

    service = WeeklyReportService(session)
    report = await service.build_weekly_report(end=end)

    assert report["total_income"] == "10000.00"
    assert report["total_expense"] == "3500.00"
    assert report["balance"] == "6500.00"
    assert report["by_category"]["food"] == "500.00"
    assert report["by_category"]["rent"] == "3000.00"
    assert len(report["anomalies"]) == 1
    assert report["anomalies"][0]["category"] == "food"
