from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from finance_planner.agents.finance_agent.graph import build_graph as build_finance_agent
from finance_planner.agents.schedule_agent.graph import build_schedule_agent
from finance_planner.config import settings

engine = create_async_engine(settings.database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class SupervisorState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    next: str

SUPERVISOR_PROMPT = """Ты — роутер. Определи, к какому агенту отправить запрос:
- "finance" — вопросы про деньги, расходы, бюджеты, накопления.
- "schedule" — вопросы про расписание, события, время.
- "FINISH" — если вопрос уже отвечен.

Верни ОДНО слово: finance, schedule или FINISH."""
async def build_supervisor(checkpointer=None):
    finance_agent = await build_finance_agent()
    async with SessionLocal() as session:
        schedule_agent = build_schedule_agent(session)
    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        api_key=settings.groq_api_key,
    )

    async def router(state: SupervisorState) -> SupervisorState:
        response = await llm.ainvoke([
            SystemMessage(content=SUPERVISOR_PROMPT),
            *state["messages"],
        ])
        decision = response.content.strip().lower()
        if "finance" in decision:
            return {"messages": state["messages"], "next": "finance"}
        if "schedule" in decision:
            return {"messages": state["messages"], "next": "schedule"}
        return {"messages": state["messages"], "next": "FINISH"}

    async def call_finance(state: SupervisorState) -> SupervisorState:
        result = await finance_agent.ainvoke({"messages": state["messages"]})
        return {"messages": result["messages"][len(state["messages"]):]}

    async def call_schedule(state: SupervisorState) -> SupervisorState:
        result = await schedule_agent.ainvoke({"messages": state["messages"]})
        return {"messages": result["messages"][len(state["messages"]):]}

    graph = StateGraph(SupervisorState)
    graph.add_node("router", router)
    graph.add_node("finance", call_finance)
    graph.add_node("schedule", call_schedule)
    graph.set_entry_point("router")
    graph.add_conditional_edges("router", lambda s: s["next"], {...})
    graph.add_edge("finance", END)
    graph.add_edge("schedule", END)

    return graph.compile(checkpointer=checkpointer)






