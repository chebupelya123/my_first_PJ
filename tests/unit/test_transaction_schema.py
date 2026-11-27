from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from finance_planner.models.transaction import Transaction
from finance_planner.schemas.transaction import TransactionCreate, TransactionRead


def _valid_payload() -> dict:
    return {
        "amount": Decimal("123.45"),
        "kind": "expense",
        "category": "food",
        "comment": None,
        "account": "card",
        "occurred_on": date(2021, 1, 1),
    }


def test_create_valid() -> None:
    tx = TransactionCreate(**_valid_payload())
    assert tx.amount == Decimal("123.45")
    assert tx.kind == "expense"


# TODO 10: тест — kind="hack" должен кинуть ValidationError
def test_create_rejects_invalid_kind() -> None:
    payload = _valid_payload()
    payload["kind"] = "hack"
    with pytest.raises(ValidationError):
        TransactionCreate(**payload)


# TODO 11: тест — account="bitcoin" должен кинуть ValidationError
def test_create_rejects_invalid_account() -> None:
    payload = _valid_payload()
    payload["account"] = "bitcoin"
    with pytest.raises(ValidationError):
        TransactionCreate(**payload)


# TODO 12: тест — amount=-5 должен кинуть ValidationError
def test_create_rejects_negative_amount() -> None:
    payload = _valid_payload()
    payload["amount"] = Decimal("-123.45")
    with pytest.raises(ValidationError):
        TransactionCreate(**payload)


# TODO 13: тест — occurred_on в будущем должен кинуть ValidationError
def test_create_rejects_future_date() -> None:
    payload = _valid_payload()
    payload["occurred_on"] = date.today() + timedelta(days=1)
    with pytest.raises(ValidationError):
        TransactionCreate(**payload)


# TODO 14: тест — ORM → Pydantic через from_attributes
def test_read_from_orm() -> None:
    orm = Transaction(
        id=1,
        amount=Decimal("123.45"),
        kind="expense",
        category="food",
        comment=None,
        account="card",
        occurred_on=date(2021, 1, 1),
        created_at=datetime(2021, 1, 1, 12, 0, 0),
    )
    read = TransactionRead.model_validate(orm)
    assert read.id == 1
    assert read.amount == Decimal("123.45")
    assert read.created_at == datetime(2021, 1, 1, 12, 0, 0)
