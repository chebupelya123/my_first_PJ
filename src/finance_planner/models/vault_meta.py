from datetime import datetime

from sqlalchemy import LargeBinary, func
from sqlalchemy.orm import Mapped, mapped_column

from finance_planner.models.base import Base


class VaultMeta(Base):
    __tablename__ = "vault_meta"

    id:Mapped[int] = mapped_column(primary_key=True)
    salt:Mapped[bytes] = mapped_column(LargeBinary)
    verifier_ciphertext:Mapped[bytes] = mapped_column(LargeBinary)
    created_at:Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

