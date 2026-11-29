from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from finance_planner.models.base import Base
from finance_planner.models.transaction import Transaction
from finance_planner.services.analytics_service import AnalyticsService


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s

    await engine.dispose()


def _tx(amount: str, category: str, kind: str = "expense", day: int = 15) -> Transaction:
    return Transaction(
        amount=Decimal(amount),
        kind=kind,
        category=category,
        comment=None,
        account="card",
        occurred_on=date(2025, 1, day),
    )


@pytest.mark.asyncio
async def test_sum_by_category_basic(session: AsyncSession) -> None:
    transactions = [
        _tx("100.00", "food"),
        _tx("200.00", "food"),
        _tx("300.00", "rent"),
    ]
    for tx in transactions:
        session.add(tx)
    await session.commit()

    service = AnalyticsService(session)
    result = await service.sum_by_category(date(2025, 1, 1), date(2025, 1, 31))

    assert result == {"food": Decimal("300.00"), "rent": Decimal("300.00")}
    # (100 + 200 = 300 для food; 300 для rent)


@pytest.mark.asyncio
async def test_sum_by_category_excludes_income(session: AsyncSession) -> None:
    transactions = [
        _tx("100.00", "food", kind="expense"),
        _tx("500.00", "salary", kind="income"),
    ]
    for tx in transactions:
        session.add(tx)
    await session.commit()

    service = AnalyticsService(session)
    result = await service.sum_by_category(date(2025, 1, 1), date(2025, 1, 31))

    assert "salary" not in result
    assert result == {"food": Decimal("100.00")}
    # Это проверка, что income НЕ попадает в расходы


@pytest.mark.asyncio
async def test_sum_by_category_excludes_out_of_range(session: AsyncSession) -> None:
    transactions = [
        _tx("100.00", "food", day=15),   # в январе — попадёт
        _tx("200.00", "food", day=5),    # ← день 5, но месяц январь — тоже попадёт
    ]
    # Для «вне периода» нужна другая дата — создадим вручную:
    transactions.append(
        Transaction(
            amount=Decimal("999.00"),
            kind="expense",
            category="food",
            comment=None,
            account="card",
            occurred_on=date(2025, 2, 15),   # февраль — НЕ попадёт
        )
    )
    for tx in transactions:
        session.add(tx)
    await session.commit()

    service = AnalyticsService(session)
    result = await service.sum_by_category(date(2025, 1, 1), date(2025, 1, 31))

    assert result == {"food": Decimal("300.00")}
    # (100 + 200, февральские 999 — не в периоде)


@pytest.mark.asyncio
async def test_sum_by_category_empty_period(session: AsyncSession) -> None:
    service = AnalyticsService(session)
    result = await service.sum_by_category(date(2025, 1, 1), date(2025, 1, 31))
    assert result == {}

@pytest.mark.asyncio
async def test_compare_periods(session: AsyncSession) -> None:
    session.add(_tx("100.00", "food", day=15))
    session.add(_tx("200.00", "food", day=20))
    session.add(_tx("300.00", "food", day=10))
    session.add(
        Transaction(
            amount=Decimal("500.00"), kind="expense", category="food",
            comment=None, account="card", occurred_on=date(2025, 2, 10),
        )
    )
    session.add(
        Transaction(
            amount=Decimal("400.00"), kind="expense", category="rent",
            comment=None, account="card", occurred_on=date(2025, 2, 15),
        )
    )
    await session.commit()

    service = AnalyticsService(session)
    result = await service.compare_periods(
        date(2025, 1, 1), date(2025, 1, 31),
        date(2025, 2, 1), date(2025, 2, 28),
    )

    assert result == {
        "food": (Decimal("600.00"), Decimal("500.00")),
        "rent": (Decimal("0"), Decimal("400.00")),
    }


@pytest.mark.asyncio
async def test_compare_periods_category_only_in_one_period(session: AsyncSession) -> None:
    session.add(_tx("100.00", "food", day=15))
    session.add(
        Transaction(
            amount=Decimal("500.00"), kind="expense", category="rent",
            comment=None, account="card", occurred_on=date(2025, 2, 10),
        )
    )
    await session.commit()

    service = AnalyticsService(session)
    result = await service.compare_periods(
        date(2025, 1, 1), date(2025, 1, 31),
        date(2025, 2, 1), date(2025, 2, 28),
    )

    assert result == {
        "food": (Decimal("100.00"), Decimal("0")),
        "rent": (Decimal("0"), Decimal("500.00")),
    }


@pytest.mark.asyncio
async def test_compare_periods_both_empty(session: AsyncSession) -> None:
    service = AnalyticsService(session)
    result = await service.compare_periods(
        date(2025, 1, 1), date(2025, 1, 31),
        date(2025, 2, 1), date(2025, 2, 28),
    )
    assert result == {}

@pytest.mark.asyncio
async def test_balance(session: AsyncSession) -> None:
    session.add(_tx("1000.00", "salary", kind="income", day=15))
    session.add(_tx("400.00", "food", kind="expense", day=15))
    session.add(
        Transaction(amount=Decimal("500.00"), kind="income", category="salary",
                    comment=None, account="card", occurred_on=date(2025, 2, 15),)
    )
    session.add(
        Transaction(amount=Decimal("700.00"), kind="expense", category="food",
                    comment=None, account="card", occurred_on=date(2025, 2, 15))
    )
    await session.commit()

    service = AnalyticsService(session)
    result = await service.balance_over_time(date(2025, 1, 1), date(2025, 2, 28))

    assert result == {
        "2025-01": Decimal("600.00"),
        "2025-02": Decimal("-200.00")
    }

@pytest.mark.asyncio
async def test_balance_over_time_only_expense(session: AsyncSession) -> None:
    session.add(_tx("300.00", "food", kind="expense", day=15))
    await session.commit()

    service = AnalyticsService(session)
    result = await service.balance_over_time(date(2025, 1, 1), date(2025, 1, 31))

    assert result == {"2025-01": Decimal("-300.00")}

@pytest.mark.asyncio
async def test_balance_over_time_empty(session: AsyncSession) -> None:
    service = AnalyticsService(session)
    result = await service.balance_over_time(date(2025, 1, 1), date(2025, 1, 31))

    assert result == {}
