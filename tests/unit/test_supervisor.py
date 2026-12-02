from datetime import date
from decimal import Decimal

import pytest
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.agents.supervisor.graph import build_supervisor
from finance_planner.models.base import Base
from finance_planner.models.transaction import Transaction



@pytest.mark.asyncio
async def test_supervisor_routes_to_finance() -> None:
    supervisor = build_supervisor()
    result = await supervisor.ainvoke({
        "messages": [HumanMessage(content="Сколько я потратил на еду в январе?")],
    })
    answer = result["messages"][-1].content
    print(f"ANSWER: {answer}")
    assert "500" in answer or "food" in answer.lower()


@pytest.mark.asyncio
async def test_supervisor_routes_to_schedule() -> None:
    supervisor = build_supervisor()
    result = await supervisor.ainvoke({
        "messages": [HumanMessage(content="Какие у меня события сегодня?")],
    })
    answer = result["messages"][-1].content
    print(f"ANSWER: {answer}")
    assert "встреча" in answer.lower() or "событ" in answer.lower()
