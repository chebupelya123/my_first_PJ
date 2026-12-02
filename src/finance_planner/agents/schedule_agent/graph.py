from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from finance_planner.agents.schedule_agent.tools import build_get_day_events_tool
from finance_planner.config import settings


class ScheduleState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


SCHEDULE_SYSTEM_PROMPT = SystemMessage(content=(
    "Ты — агент расписания. Отвечай на вопросы о событиях, встречах, времени. "
    "ВСЕГДА вызывай tool get_today_events для вопросов про 'сегодня', 'события', 'встречи'."
))


def build_schedule_agent():
    tools = [build_get_day_events_tool()]
    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        api_key=settings.groq_api_key,
    ).bind_tools(tools)

    async def call_llm(state: ScheduleState) -> ScheduleState:
        response = await llm.ainvoke([SCHEDULE_SYSTEM_PROMPT, *state["messages"]])
        return {"messages": [response]}

    def should_continue(state: ScheduleState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:   # ← tool_calls
            return "tools"
        return END

    graph = StateGraph(ScheduleState)
    graph.add_node("llm", call_llm)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge("tools", "llm")
    graph.set_entry_point("llm")
    graph.add_conditional_edges("llm", should_continue, {"tools": "tools", END: END})
    return graph.compile()
