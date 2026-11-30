import pytest

from finance_planner.agents.finance_agent.simple_graph import build_graph


@pytest.mark.asyncio
async def test_work_agent():
    graph = build_graph()
    result = await graph.ainvoke({"question": "Скажи 'привет' одним словом."})
    assert "answer" in result
    assert len(result["answer"]) > 0
