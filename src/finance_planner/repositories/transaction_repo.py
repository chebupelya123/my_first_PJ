from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.transaction import Transaction
from finance_planner.schemas.transaction import TransactionCreate


class TransactionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, payload: TransactionCreate) -> Transaction:
        orm = Transaction(**payload.model_dump())
        self.session.add(orm)
        await self.session.flush()
        return orm

    async def get_by_id(self, tx_id: int) -> Transaction | None:
        return await self.session.get(Transaction, tx_id)


    async def list_all(self) -> list[Transaction]:
        result = await self.session.execute(select(Transaction))
        return list(result.scalars().all())

    async def update(self, orm: Transaction, payload: TransactionCreate) -> Transaction:
        for field, value in payload.model_dump().items():
            setattr(orm, field, value)
        await self.session.flush()
        return orm

    async def delete(self, orm: Transaction) -> None:
        await self.session.delete(orm)
        await self.session.flush()





