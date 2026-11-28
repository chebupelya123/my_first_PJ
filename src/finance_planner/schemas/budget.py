from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BudgetBase(BaseModel):
    category: str = Field(min_length=1, max_length=64)
    month: date
    amount: Decimal = Field(gt=0, decimal_places=2,max_digits=12)

    @field_validator("month")
    @classmethod
    def month_validator(cls, v: date) -> date:
        if v.day != 1:
            raise ValueError("month must be the first day of the month")
        return v





class BudgetCreate(BudgetBase):
    """Что принимаем от клиента. Без id и created_at."""


class BudgetRead(BudgetBase):
    """Что отдаём клиенту. С id и created_at."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
