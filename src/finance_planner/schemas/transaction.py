from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionBase(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    kind: Literal["income", "expense"]
    category: str = Field(min_length=1, max_length=64)
    comment: str | None = Field(max_length=255, default=None)
    account: Literal["cash","card"]
    occurred_on: date

    @field_validator("occurred_on")
    @classmethod
    def occurred_on_validator(cls,  v: date) -> date:
        if v > date.today():
            raise ValueError("occurred_on must be in the future")
        return v

class TransactionCreate(TransactionBase):
    """Что принимаем от клиента при создании. Без id и created_at."""
    pass


class TransactionRead(TransactionBase):
    """Что отдаём клиенту. С id и created_at."""
    model_config = ConfigDict(from_attributes=True)
    id:int
    created_at: datetime

