from datetime import date
from decimal import Decimal

import pytest
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.agents.supervisor.graph import build_supervisor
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
async def test_supervisor_routes_to_finance(session: AsyncSession) -> None:
    session.add(Transaction(
        amount=Decimal("500.00"), kind="expense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 15),
    ))
    await session.commit()

    supervisor = build_supervisor(session)
    result = await supervisor.ainvoke({
        "messages": [HumanMessage(content="Сколько я потратил на еду в январе?")],
    })
    answer = result["messages"][-1].content
    print(f"ANSWER: {answer}")
    assert "500" in answer or "food" in answer.lower()


@pytest.mark.asyncio
async def test_supervisor_routes_to_schedule(session: AsyncSession) -> None:
    supervisor = build_supervisor(session)
    result = await supervisor.ainvoke({
        "messages": [HumanMessage(content="Какие у меня события сегодня?")],
    })
    answer = result["messages"][-1].content
    print(f"ANSWER: {answer}")
    assert "встреча" in answer.lower() or "событ" in answer.lower()
