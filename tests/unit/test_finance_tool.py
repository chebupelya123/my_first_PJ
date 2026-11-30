from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.agents.finance_agent.tools import build_sum_by_category_tool
from finance_planner.models.base import Base
from finance_planner.models.transaction import Transaction


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as f:
        yield f
    await engine.dispose()

@pytest.mark.asyncio
async def test_sum_by_category_tools(session: AsyncSession) -> None:
    for amount, category in [("100.00", "food"), ("200.00", "food"), ("300.00", "rent")]:
        session.add(Transaction(
            amount=Decimal(amount),
            kind="expense",
            category=category,
            comment=None,
            account="card",
            occurred_on=date(2025,1,15)
        ))
    await session.commit()

    tool = build_sum_by_category_tool(session)
    result = await tool.ainvoke({
        "start": date(2025,1,1),
        "end": date(2025,1,31),
    })

    assert result["total"] == "600.00"
    assert len(result["items"]) == 2
    items = {i["category"]: i["total"] for i in result["items"]}
    assert items["food"] == "300.00"
    assert items["rent"] == "300.00"

