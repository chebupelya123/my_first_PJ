from datetime import date
from decimal import Decimal

from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.services.analytics_service import AnalyticsService
from finance_planner.services.budget_service import BudgetService
from finance_planner.services.report_service import WeeklyReportService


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
            "Аргументы: start, end — даты в формате YYYY-MM-DD. "
            "Если пользователь говорит 'в январе 2025', передай "
            "start='2025-01-01', end='2025-01-31'. "
            "Если 'в этом месяце' — используй текущий месяц. "
            "Используй для вопросов 'сколько я потратил', 'расходы за период'."
        ),
        args_schema=SumByCategoryInput,
    )

class CheckBudgetsInput(BaseModel):
    month: date

async def _check_budgets_impl(session: AsyncSession,month:date) -> dict:
    result = await BudgetService(session).check_budgets(month)
    return {"items": result}


def build_check_budgets_tool(session: AsyncSession) -> StructuredTool:
    async def _call(month: date) -> dict:
        return await _check_budgets_impl(session, month)
    return StructuredTool(
        coroutine=_call,
        name="check_budgets",
        description=(
            "Проверить, превышены ли бюджеты за месяц. "
            "Аргумент: month — дата первого числа месяца (YYYY-MM-01). "
            "Возвращает список категорий с бюджетом, фактом и флагом 'over'. "
            "Используй для вопросов 'где я перерасходую', 'превышен ли бюджет'."
        ),
        args_schema=CheckBudgetsInput,
    )

class ForecastBalanceInput(BaseModel):
    start: date
    end: date

async def _forecast_balance_impl(session: AsyncSession, start: date, end: date) -> dict:
    return await AnalyticsService(session).forecast_balance(start, end)

def build_forecast_balance_tool(session: AsyncSession) -> StructuredTool:
    async def _call(start: date, end: date) -> dict:
        return await _forecast_balance_impl(session, start, end)

    return StructuredTool(
        coroutine=_call,
        name="forecast_balance",
        description=(
            "Прогноз баланса на конец периода. "
            "Аргументы: start, end — даты (YYYY-MM-DD). "
            "Возвращает прогноз, средний дневной расход, "
            "дней до конца и флаг 'is_enough' (хватит ли денег). "
            "Используй для вопросов 'хватит ли мне до зарплаты', 'достаточно ли денег'."
        ),
        args_schema=ForecastBalanceInput,

    )

class SavingPlanInput(BaseModel):
    target_amount: Decimal
    target_date: date

async def _saving_plan_impl(
        session: AsyncSession, target_amount: Decimal, target_date: date
) -> dict:
    return await AnalyticsService(session).savings_plan(target_amount, target_date)


def build_saving_plan_tool(session: AsyncSession) -> StructuredTool:
    async def _call(target_amount: Decimal, target_date: date) -> dict:
        return await _saving_plan_impl(session, target_amount, target_date)

    return StructuredTool(
        coroutine=_call,
        name="saving_plan",
        description=(
            "План накоплений: сколько откладывать в месяц, чтобы накопить "
            "target_amount к target_date. "
        "Аргументы: target_amount (Decimal), target_date (YYYY-MM-DD). "
        "ВАЖНО: target_date — это КОНЕЦ периода. "
        "Пример: 'к декабрю 2025' → target_date='2025-12-31' (НЕ '2025-12-01'). "
        "Если пользователь говорит 'к концу месяца', используй последний день месяца. "
        ),
        args_schema=SavingPlanInput,
    )

class WeeklyReportInput(BaseModel):
    end_date: str | None = None

async def _get_weekly_report_impl(session: AsyncSession,
                                  end_date: str | None=None) -> dict:
    service = WeeklyReportService(session)
    end = date.fromisoformat(end_date) if end_date else None
    return await service.build_weekly_report(end=end)

def build_weekly_report_tool(session: AsyncSession) -> StructuredTool:
    async def _call(end_date: str | None=None) -> dict:
        return await _get_weekly_report_impl(session, end_date)
    return StructuredTool(
        coroutine=_call,
        name="weekly_report",
        description=(
            "Отчёт за последние 7 дней (или за указанную дату). "
            "Возвращает: доходы, расходы по категориям, баланс, аномалии (рост > 50%). "
            "Аргумент: end_date (YYYY-MM-DD, опционально, по умолчанию — сегодня). "
            "Используй для вопросов 'как прошла неделя', 'итоги за неделю', 'где я перерасходую'."
        ),
        args_schema=WeeklyReportInput,
    )









