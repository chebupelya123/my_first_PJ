from datetime import date
from decimal import Decimal

import pytest
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.agents.finance_agent.graph import build_graph
from finance_planner.models.base import Base
from finance_planner.models.budget import Budget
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
async def test_agent_uses_sum_by_category(session: AsyncSession) -> None:
    session.add(Transaction(
        amount=Decimal("500.00"), kind="expense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 15),
    ))
    await session.commit()

    graph = build_graph(session)
    result = await graph.ainvoke({
        "messages": [HumanMessage(content="Сколько я потратил на еду в январе 2025?")],
    })
    answer = result["messages"][-1].content
    assert "500" in answer or "food" in answer.lower()


@pytest.mark.asyncio
async def test_agent_uses_check_budgets(session: AsyncSession) -> None:
    # Создать бюджет 500 на food, транзакцию 600 (превышение)
    session.add(Budget(category="food", month=date(2025, 1, 1), amount=Decimal("500.00")))
    session.add(Transaction(
        amount=Decimal("600.00"), kind="expense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 15),
    ))
    await session.commit()

    graph = build_graph(session)
    result = await graph.ainvoke({
        "messages": [HumanMessage(content="Где я перерасходую в январе 2025?")],
    })
    answer = result["messages"][-1].content
    assert "food" in answer.lower() or "превыш" in answer.lower()


@pytest.mark.asyncio
async def test_agent_uses_forecast_balance(session: AsyncSession) -> None:
    session.add(Transaction(
        amount=Decimal("10000.00"), kind="income", category="salary",
        comment=None, account="card", occurred_on=date(2025, 1, 1),
    ))
    session.add(Transaction(
        amount=Decimal("100.00"), kind="exxpense", category="food",
        comment=None, account="card", occurred_on=date(2025, 1, 15),
    ))
    await session.commit()

    graph = build_graph(session)
    result = await graph.ainvoke({
        "messages": [HumanMessage(content="Хватит ли мне денег до конца января 2025?")],
    })
    answer = result["messages"][-1].content
    # TODO 2: проверить, что ответ содержит "хватит" или "достаточно" или "9900" или "прогноз"
    assert "хватит" in answer.lower() or "достаточно" in answer.lower() or "9900" in answer

@pytest.mark.asyncio
async def test_agent_uses_savings_plan(session: AsyncSession) -> None:
    session.add(Transaction(
        amount=Decimal("5000.00"), kind="income", category="salary",
        comment=None, account="card", occurred_on=date(2025, 1, 1),
    ))
    await session.commit()

    graph = build_graph(session)
    result = await graph.ainvoke({
        "messages": [HumanMessage(
            content="Сколько мне откладывать в месяц, чтобы накопить 50000 к декабрю 2026?"
        )],
    })
    answer = result["messages"][-1].content
    print(f"ANSWER: {answer}")

    assert ("откладывать" in answer.lower() or "месяц" in answer.lower()
            or "50000" in answer.lower() or "накопить" in answer.lower())


