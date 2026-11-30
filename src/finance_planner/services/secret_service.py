
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.repositories.secret_repo import SecretRepository
from finance_planner.schemas.vault import SecretCreate, SecretRead
from finance_planner.services import vault_service


class InvalidMasterPasswordError(Exception):
    """Неверный мастер-пароль."""

class SecretKeyNotFoundError(Exception):
    """Секрет не найден."""


class SecretService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = SecretRepository(session)

    async def unlock_or_init(self, master_password: str) -> bool:
        """Если блокнота нет — создать. Если есть — проверить пароль."""
        meta = await self.repo.get_meta()
        if meta is None:
            salt = vault_service.new_salt()
            verifier = vault_service.build_verifier(master_password,salt)
            await self.repo.create_meta(salt, verifier)
            await self.session.commit()
            return True
        elif vault_service.check_verifier(master_password, meta.salt,meta.verifier_ciphertext):
            return True
        raise InvalidMasterPasswordError()

    async def create(self, payload: SecretCreate) -> SecretRead:
        await self.unlock_or_init(payload.master_password)
        salt = vault_service.new_salt()
        ciphertext = vault_service.encrypt(payload.master_password, salt, payload.value)
        orm = await self.repo.create(payload.label, ciphertext, salt)
        await self.session.commit()
        return SecretRead.model_validate(orm)

    async def list_all(self) -> list[SecretRead]:
        orms = await self.repo.list_all()
        return [SecretRead.model_validate(orm) for orm in orms]

    async def reveal(self, secret_id:int, master_password:str) -> str:
        await self.unlock_or_init(master_password)
        orm = await self.repo.get_by_id(secret_id)
        if orm is None:
            raise SecretKeyNotFoundError(secret_id)
        return vault_service.decrypt(master_password,orm.salt,orm.ciphertext)
