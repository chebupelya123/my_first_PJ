from datetime import date
from decimal import Decimal

from fastmcp import FastMCP
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from finance_planner.config import settings
from finance_planner.services.analytics_service import AnalyticsService
from finance_planner.services.budget_service import BudgetService
from finance_planner.services.report_service import WeeklyReportService

mcp = FastMCP("finance-tools")

engine = create_async_engine(settings.database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


@mcp.tool()
async def sum_by_category(start: str, end: str) -> dict:
    """Сумма расходов по категориям за период [start, end] (YYYY-MM-DD)."""
    async with SessionLocal() as session:
        service = AnalyticsService(session)
        result = await service.sum_by_category(
            date.fromisoformat(start),
            date.fromisoformat(end),
        )
        return {
            "items": [{"category": cat, "total": str(total)} for cat, total in result.items()],
            "total": str(sum(result.values(), Decimal("0"))),
        }


@mcp.tool()
async def check_budgets(month: str) -> dict:
    """Проверить, превышены ли бюджеты за месяц (YYYY-MM-01)."""
    async with SessionLocal() as session:
        service = BudgetService(session)
        result = await service.check_budgets(
            date.fromisoformat(month),
        )
        return {"items": result}

@mcp.tool()
async def forecast_balance(start: str, end: str) -> dict:
    """Прогноз баланса на конец периода."""
    async with SessionLocal() as session:
        service = AnalyticsService(session)
        return await service.forecast_balance(
            date.fromisoformat(start),
            date.fromisoformat(end),
        )



@mcp.tool()
async def savings_plan(target_amount: str, target_date: str) -> dict:
    """План накоплений."""
    async with SessionLocal() as session:
        service = AnalyticsService(session)
        return await service.savings_plan(
            Decimal(target_amount),
            date.fromisoformat(target_date),
        )

@mcp.tool()
async def get_weekly_report(end_date: str = "") -> dict:
    """Отчёт за последние 7 дней (или за указанную дату)."""
    async with SessionLocal() as session:
        service = WeeklyReportService(session)
        end = date.fromisoformat(end_date) if end_date else None
        return await service.build_weekly_report(end=end)


if __name__ == "__main__":
    mcp.run()
