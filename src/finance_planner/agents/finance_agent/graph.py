from typing import Annotated, TypedDict

from langchain.mcp import MCPAdapter
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from finance_planner.config import settings


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


FINANCE_SYSTEM_PROMPT = SystemMessage(content=(
    "Ты — финансовый ассистент. Сегодня 2025 год. "
    "Если пользователь говорит 'в январе' без года — используй 2025. "
    "ВСЕГДА вызывай tool для вопросов про суммы/расходы."
))


async def build_graph():   # ← async, без session
    adapter = MCPAdapter({
        "mcpServers": {
            "finance": {
                "command": "uv",
                "args": ["run", "python", "-m", "finance_planner.mcp.server"],
                "transport": "stdio",
            }
        }
    })
    tools = await adapter.list_tools()
    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        api_key=settings.groq_api_key,
    ).bind_tools(tools)

    async def call_llm(state: AgentState) -> AgentState:
        response = await llm.ainvoke([FINANCE_SYSTEM_PROMPT, *state["messages"]])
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
