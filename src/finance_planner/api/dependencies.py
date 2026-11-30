from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.db.engine import SessionLocal
from finance_planner.services.analytics_service import AnalyticsService
from finance_planner.services.budget_service import BudgetService
from finance_planner.services.secret_service import SecretService
from finance_planner.services.transaction_service import TransactionService


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI-зависимость: сессия на время запроса."""
    async with SessionLocal() as session:
        yield session


async def get_transaction_service(
    session: AsyncSession = Depends(get_session),
) -> TransactionService:
    """FastAPI-зависимость: сервис, собранный из сессии."""
    return TransactionService(session)

async def get_budget_service(
    session: AsyncSession = Depends(get_session),
) -> BudgetService:
    return BudgetService(session)

async def get_analytics_service(
    session: AsyncSession = Depends(get_session),
) -> AnalyticsService:
    return AnalyticsService(session)

async def get_secret_service(
        session: AsyncSession = Depends(get_session),
) -> SecretService:
    return SecretService(session)
