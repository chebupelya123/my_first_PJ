from datetime import date
from decimal import Decimal

from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.services.analytics_service import AnalyticsService


class SumByCategoryInput(BaseModel):
    start: date
    end: date

class CategoryTotal(BaseModel):
    category: str
    total: Decimal

class SumByCategoryOutput(BaseModel):
    items: list[CategoryTotal]
    total: Decimal

async def _sum_by_category_impl(
        session: AsyncSession,
        start: date,
        end: date,
) -> dict:
    result = await AnalyticsService(session).sum_by_category(start, end)
    return {
        "items": [{"category": cat, "total": str(total)} for cat, total in result.items()],
        "total": str(sum(result.values(), Decimal("0"))),
    }

def build_sum_by_category_tool(session: AsyncSession) -> StructuredTool:
    async def _call(start: date, end: date) -> dict:
        return await _sum_by_category_impl(session, start, end)
    return StructuredTool(
        coroutine=_call,
        name="sum_by_category",
        description=(
            "Сумма расходов по категориям за период. "
            "Возвращает список категорий с суммами и общий итог. "
            "Используй, когда пользователь спрашивает "
            "'сколько я потратил на X' или 'расходы за период'."
        ),
        args_schema=SumByCategoryInput,
    )


