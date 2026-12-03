from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.agents.finance_agent.tools import build_weekly_report_tool
from finance_planner.models.base import Base
from finance_planner.models.transaction import Transaction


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
async def test_weekly_report_tool(session: AsyncSession) -> None:
    session.add(Transaction(
        amount=Decimal("10000.00"), kind="income", category="salary",
        comment=None, account="card", occurred_on=date(2025, 1, 10),
    ))
    session.add(Transaction(
        amount=Decimal("500.00"), kind="expense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 12),
    ))
    await session.commit()

    tool = build_weekly_report_tool(session)
    result = await tool.ainvoke({"end_date": "2025-01-15"})

    assert result["total_income"] == "10000.00"
    assert result["total_expense"] == "500.00"
    assert result["balance"] == "9500.00"
