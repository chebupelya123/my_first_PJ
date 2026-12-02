
import pytest
from langchain_core.messages import HumanMessage

from finance_planner.agents.supervisor.graph import build_supervisor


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
