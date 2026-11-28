from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.budget import Budget
from finance_planner.schemas.budget import BudgetCreate


class BudgetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, payload: BudgetCreate) -> Budget:
        orm = Budget(**payload.model_dump())
        self.session.add(orm)
        await self.session.flush()
        return orm

    async def get_by_id(self, budget_id: int) -> Budget | None:
        return await self.session.get(Budget, budget_id)

    async def get_by_category_month(self, category: str, month: date) -> Budget | None:
        result = await self.session.execute(select(Budget).where(
            Budget.category == category,
            Budget.month == month)
        )
        return result.scalar_one_or_none()

    async def update(self, orm: Budget, payload: BudgetCreate) -> Budget:
        for field, value in payload.model_dump().items():
            setattr(orm, field, value)
        await self.session.flush()
        return orm


    async def list_all(self) -> list[Budget]:
        result = await self.session.execute(select(Budget))
        return list(result.scalars().all())

    async def delete(self, orm: Budget) -> None:
        await self.session.delete(orm)
        await self.session.flush()







