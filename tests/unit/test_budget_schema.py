from datetime import date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from finance_planner.models.budget import Budget
from finance_planner.schemas.budget import BudgetCreate, BudgetRead


def _valid_payload() -> dict:
    return {
        "category": "food",
        "month": date(2025, 1, 1),
        "amount": Decimal("500.00"),
    }

def test_create_valid() -> None:
    budget = BudgetCreate(**_valid_payload())
    assert budget.category == "food"
    assert budget.month == date(2025, 1, 1)
    assert budget.amount == Decimal("500.00")

def test_create_reject_invalid_month() -> None:
    payload = _valid_payload()
    payload["month"] = date(2025, 1, 15)
    with pytest.raises(ValidationError):
        BudgetCreate(**payload)

def test_create_reject_invalid_amount() -> None:
    payload = _valid_payload()
    payload["amount"] = Decimal("0")
    with pytest.raises(ValidationError):
        BudgetCreate(**payload)

def test_read_from_orm() -> None:
    orm = Budget(
        id=1,
        category="food",
        month=date(2025, 1, 1),
        amount=Decimal("500.00"),
        created_at=datetime(2025, 1, 1, 12, 0, 0),
    )
    read = BudgetRead.model_validate(orm)
    assert read.id == 1
    assert read.category == "food"
    assert read.amount == Decimal("500.00")

def test_create_rejects_empty_category() -> None:
    payload = _valid_payload()
    payload["category"] = ""
    with pytest.raises(ValidationError):
        BudgetCreate(**payload)
