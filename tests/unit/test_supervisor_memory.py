import pytest
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver

from finance_planner.agents.supervisor.graph import build_supervisor


@pytest.mark.asyncio
async def test_supervisor_remembers_context() -> None:
    checkpointer = MemorySaver()
    supervisor = await build_supervisor(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": "user-1"}}

    # Первый запрос
    await supervisor.ainvoke({
        "messages": [HumanMessage(content="Сколько я потратил на еду в январе 2025?")],
    }, config)

    # Второй запрос — без «еды», но supervisor ПОМНИТ
    result = await supervisor.ainvoke({
        "messages": [HumanMessage(content="А в феврале?")],
    }, config)

    answer = result["messages"][-1].content
    print(f"ANSWER: {answer}")
    # TODO: assert "феврал" in answer.lower() or "food" in answer.lower()
