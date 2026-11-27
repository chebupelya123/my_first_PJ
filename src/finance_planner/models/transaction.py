from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from finance_planner.models.base import Base


class Transaction(Base):
    __tablename__ = "transactions"
    id:Mapped[int] = mapped_column(primary_key=True)
    amount:Mapped[Decimal] = mapped_column(Numeric(12,2))
    kind:Mapped[str] = mapped_column(String(16))
    category:Mapped[str] = mapped_column(String(64))
    comment: Mapped[str|None] = mapped_column(String(255), default=None)
    account:Mapped[str] = mapped_column(String(34))
    occurred_on:Mapped[date] = mapped_column()
    created_at:Mapped[datetime] = mapped_column(default=func.now(),server_default=func.now())






