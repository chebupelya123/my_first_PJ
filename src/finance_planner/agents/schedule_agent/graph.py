import json
from datetime import date, datetime
from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import interrupt
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.agents.schedule_agent.tools import build_get_day_events_tool
from finance_planner.config import settings
from finance_planner.services.schedule_service import ScheduleService


class ScheduleState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


SCHEDULE_SYSTEM_PROMPT = SystemMessage(content=(
    "Ты — агент расписания. Отвечай на вопросы о событиях, встречах, времени. "
    "ВСЕГДА вызывай tool get_today_events для вопросов про 'сегодня', 'события', 'встречи'."
))


def build_schedule_agent(session: AsyncSession | None = None):
    if session is None:
        # Создаем временную сессию если не передана
        temp_engine = create_async_engine(settings.database_url)
        temp_session_maker = async_sessionmaker(temp_engine, expire_on_commit=False)
        session = temp_session_maker()

    tools = [build_get_day_events_tool(session)]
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


class PlanState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    task_title: str
    task_duration_minutes: int
    task_days:str
    plan: list[dict]
    status: str

class ExtractedTask(BaseModel):
    title:str
    duration_minutes:int
    day:str



engine = create_async_engine(settings.database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

SCHEDULE_SYSTEM_PROMPT = SystemMessage(content=(
    "Ты — агент расписания. Извлеки задачу из текста. "
    "Верни JSON: {title, duration_minutes, day}. "
    "Сегодня 2025 год."
))

async def parse_request(state: PlanState) -> PlanState:
    llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0, api_key=settings.groq_api_key)
    response = await llm.ainvoke([SCHEDULE_SYSTEM_PROMPT, *state["messages"]])
    content = response.content.strip()
    # Убираем возможные ```json ... ```
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        return {"task_title": "unknown", "task_duration_minutes": 60, "task_days": "2025-01-15"}
    return {
        "task_title": parsed.get("title", "unknown"),
        "task_duration_minutes": parsed.get("duration_minutes", 60),
        "task_days": parsed.get("day", "2025-01-15"),
    }


async def build_plan(state: PlanState) -> PlanState:
    day = date.fromisoformat(state["task_days"])
    async with SessionLocal() as session:
        service = ScheduleService(session)
        slots = await service.find_free_slots(day)
        duration = state["task_duration_minutes"]
        # Найти первое окно, где хватает времени
        for start, end in slots:
            start_dt = datetime.combine(day, start)
            end_dt = datetime.combine(day, end)
            if (end_dt - start_dt).seconds // 60 >= duration:
                return {"plan": [{"start": start.isoformat(), "end": end.isoformat()}]}
    return {"plan": [], "status": "no_slots"}

async def confirm_plan(state: PlanState) -> PlanState:
    if not state["plan"]:
        return {"status": "no_slots"}
    answer = interrupt({
        "plan": state["plan"],
        "question": f"Запланировать '{state['task_title']}' на {state['plan'][0]['start']}?",
    })
    if answer == "approve":
        return {"status": "approved"}
    return {"status": "rejected"}

def build_schedule_graph():
    graph = StateGraph(PlanState)
    graph.add_node("parse", parse_request)
    graph.add_node("build", build_plan)
    graph.add_node("confirm", confirm_plan)

    graph.set_entry_point("parse")
    graph.add_edge("parse", "build")
    graph.add_edge("build", "confirm")
    graph.add_edge("confirm", END)

    return graph






