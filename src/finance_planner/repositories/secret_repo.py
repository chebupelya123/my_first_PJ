from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.secret import Secret
from finance_planner.models.vault_meta import VaultMeta


class SecretRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, label:str, ciphertext:bytes, salt:bytes) -> Secret:
        orm = Secret(label=label, ciphertext=ciphertext, salt=salt)
        self.session.add(orm)
        await self.session.flush()
        return orm

    async def get_by_id(self, secret_id:int) -> Secret | None:
        return await self.session.get(Secret, secret_id)

    async def list_all(self) -> list[Secret]:
        result = await self.session.execute(select(Secret))
        return list(result.scalars().all())

    async def get_meta(self) -> VaultMeta | None:
        result = await self.session.execute(select(VaultMeta))
        return result.scalar_one_or_none()

    async def create_meta(self, salt:bytes, verifier:bytes) -> VaultMeta:
        orm = VaultMeta(salt=salt, verifier_ciphertext=verifier)
        self.session.add(orm)
        await self.session.flush()
        return orm
