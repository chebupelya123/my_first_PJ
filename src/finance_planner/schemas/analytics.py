from decimal import Decimal

from pydantic import BaseModel


class CategorySum(BaseModel):
    category: str
    total: Decimal

class PeriodComparison(BaseModel):
    category: str
    total_a: Decimal
    total_b: Decimal

class BalancePoint(BaseModel):
    month: str
    balance: Decimal
