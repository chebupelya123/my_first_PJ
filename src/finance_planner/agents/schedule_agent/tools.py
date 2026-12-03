from datetime import date

from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.schedule import Event


class GetTodayEventInput(BaseModel):
    day: date


async def _get_today_event_impl(session: AsyncSession, day: date) -> dict:
    stmt = select(Event).where(Event.day == day).order_by(Event.start_time)
    result = await session.execute(stmt)
    events = result.scalars().all()

    return {
        "events": [
            {"time": e.start_time.isoformat(), "title": e.title} for e in events
        ]
    }


def build_get_day_events_tool(session: AsyncSession) -> StructuredTool:
    async def _call(day: date) -> dict:
        return await _get_today_event_impl(session, day)

    return StructuredTool(
        coroutine=_call,
        name="get_today_events",
        description="События на день. Аргумент: day (YYYY-MM-DD).",
        args_schema=GetTodayEventInput,
    )
