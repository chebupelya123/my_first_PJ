from datetime import date

from langchain_core.tools import StructuredTool
from pydantic import BaseModel


class GetTodayEventInput(BaseModel):
    day: date

async def _get_today_event_impl(day: date) -> dict:
    return {
        "event": [
            {"time": "10:00", "title": "Встреча с команда"},
            {"time": "14:00", "title": "Обед"},
        ]
    }

def build_get_day_events_tool() ->StructuredTool:
    async def _call(day: date) -> dict:
        return await _get_today_event_impl(day)

    return StructuredTool(
        coroutine=_call,
        name="get_today_events",
        description="События на день. Аргумент: day (YYYY-MM-DD).",
        args_schema=GetTodayEventInput,
    )
