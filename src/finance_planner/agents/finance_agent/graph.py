from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langchain_ollama import ChatOllama
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.agents.finance_agent.tools import (
    build_check_budgets_tool,
    build_forecast_balance_tool,
    build_saving_plan_tool,
    build_sum_by_category_tool,
)


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def build_graph(session: AsyncSession):
    tools = [
        build_sum_by_category_tool(session),
        build_check_budgets_tool(session),
        build_forecast_balance_tool(session),
        build_saving_plan_tool(session)
    ]
    llm = ChatOllama(model="qwen2.5:7b", temperature=0).bind_tools(tools)

    async def call_llm(state: AgentState) -> AgentState:
        response = await llm.ainvoke(state["messages"])
        return {"messages": [response]}

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("llm", call_llm)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge("tools", "llm")
    graph.set_entry_point("llm")
    graph.add_conditional_edges("llm", should_continue, {"tools": "tools", END: END})
    return graph.compile()
