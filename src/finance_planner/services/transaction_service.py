from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.repositories.transaction_repo import TransactionRepository
from finance_planner.schemas.transaction import TransactionCreate, TransactionRead
from finance_planner.services.exceptions import TransactionNotFoundError


class TransactionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = TransactionRepository(session)

    async def create(self, payload: TransactionCreate) -> TransactionRead:
        orm = await self.repo.create(payload)
        await self.session.commit()
        return TransactionRead.model_validate(orm)

    async def get(self, tx_id: int) -> TransactionRead | None:
        orm = await self.repo.get_by_id(tx_id)
        if orm is None:
            return None
        return TransactionRead.model_validate(orm)

    async def update(self, tx_id: int, payload: TransactionCreate) -> TransactionRead:
        orm = await self.repo.get_by_id(tx_id)
        if orm is None:
            raise TransactionNotFoundError(tx_id)
        orm = await self.repo.update(orm, payload)
        await self.session.commit()
        return TransactionRead.model_validate(orm)

    async def delete(self, tx_id: int) -> None:
        orm = await self.repo.get_by_id(tx_id)
        if orm is None:
            raise TransactionNotFoundError(tx_id)
        await self.repo.delete(orm)
        await self.session.commit()

    async def list_all(self) -> list[TransactionRead]:
        orms = await self.repo.list_all()
        return [TransactionRead.model_validate(orm) for orm in orms]
