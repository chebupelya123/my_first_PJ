from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.repositories.budget_repo import BudgetRepository
from finance_planner.schemas.budget import BudgetCreate, BudgetRead
from finance_planner.services.analytics_service import AnalyticsService
from finance_planner.services.exceptions import (
    BudgetAlreadyExistsError,
    BudgetNotFoundError,
)


class BudgetService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = BudgetRepository(session)

    async def create(self, payload: BudgetCreate) -> BudgetRead:
        try:
            orm = await self.repo.create(payload)  # ← flush здесь, IntegrityError здесь
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if "UNIQUE constraint failed: budgets.category, budgets.month" in str(exc.orig):
                raise BudgetAlreadyExistsError(payload.category, payload.month) from exc
            raise
        return BudgetRead.model_validate(orm)

    async def get(self, budget_id: int) -> BudgetRead | None:
        orm = await self.repo.get_by_id(budget_id)
        if orm is None:
            return None
        return BudgetRead.model_validate(orm)

    async def list_all(self) -> list[BudgetRead]:
        orms = await self.repo.list_all()
        return [BudgetRead.model_validate(orm) for orm in orms]

    async def update(self, budget_id: int, payload: BudgetCreate) -> BudgetRead:
        orm = await self.repo.get_by_id(budget_id)
        if orm is None:
            raise BudgetNotFoundError(budget_id)
        try:
            orm = await self.repo.update(orm, payload)
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if "UNIQUE constraint failed: budgets.category, budgets.month" in str(exc.orig):
                raise BudgetAlreadyExistsError(payload.category, payload.month) from exc
            raise
        return BudgetRead.model_validate(orm)

    async def delete(self, budget_id: int) -> None:
        orm = await self.repo.get_by_id(budget_id)
        if orm is None:
            raise BudgetNotFoundError(budget_id)
        await self.repo.delete(orm)
        await self.session.commit()

    async def check_budgets(self, month: date) -> list[dict]:
        budgets = await self.repo.list_all()
        month_budgets = [b for b in budgets if b.month == month]

        analytics = AnalyticsService(self.session)
        start = month.replace(day=1)

        if month.month == 12:
            end = date(month.year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(month.year, month.month +1, 1) - timedelta(days=1)

        facts = await analytics.sum_by_category(start, end)

        result = []
        for b in month_budgets:
            fact = facts.get(b.category, Decimal("0"))
            result.append({
                "category": b.category,
                "budget": str(b.amount),
                "fact": str(fact),
                "over": fact > b.amount,
            })
        return result



