from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.transaction import Transaction


class AnalyticsService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def sum_by_category(self, start: date, end: date) -> dict[str, Decimal]:
        """Сумма расходов по категориям за период [start, end]."""
        stmt = (
            select(
                Transaction.category,
                func.sum(Transaction.amount).label("total"),
            )
            .where(
                Transaction.kind == "expense",
                Transaction.occurred_on >= start,
                Transaction.occurred_on <= end,
            )
            .group_by(
                Transaction.category
            )
        )
        result = await self.session.execute(stmt)
        return {category: total for category, total in result.all()}

    async def compare_periods(
            self,
            start_a: date,
            end_a: date,
            start_b: date,
            end_b: date,
    ) -> dict[str,tuple[Decimal, Decimal]]:
        """Сравнить расходы по категориям за два периода."""
        a = await self.sum_by_category(start_a, end_a)
        b = await self.sum_by_category(start_b, end_b)
        all_categories = set(a) | set(b)
        return {cat: (a.get(cat,Decimal("0")), b.get(cat,Decimal("0"))) for cat in all_categories}

    async def balance_over_time(self, start: date, end: date) -> dict[str, Decimal]:
        """Доходы минус расходы по месяцам за период."""
        income_by_month = (
            select(
                func.strftime("%Y-%m", Transaction.occurred_on).label("month"),
                func.sum(Transaction.amount).label("total"),
            ).where(
                Transaction.kind == "income",
                Transaction.occurred_on >= start,
                Transaction.occurred_on <= end,
            ).group_by("month")
        )
        expense_by_month = (
            select(
                func.strftime("%Y-%m", Transaction.occurred_on).label("month"),
                func.sum(Transaction.amount).label("total"),
            ).where(
                Transaction.kind == "expense",
                Transaction.occurred_on >= start,
                Transaction.occurred_on <= end,
            ).group_by("month")
        )
        result_income = await self.session.execute(income_by_month)
        result_expense = await self.session.execute(expense_by_month)

        income = {month: total for month, total in result_income.all()}
        expense = {month: total for month, total in result_expense.all()}

        all_months = set(income) | set(expense)
        return {
            month: income.get(month, Decimal("0")) - expense.get(month, Decimal("0"))
            for month in all_months
        }

    async def forecast_balance(self, start: date, end: date) -> dict:
        thirty_days_ago = start - timedelta(days=30)
        expenses = await self.sum_by_category(thirty_days_ago,start)
        total_expense = sum(expenses.values(), Decimal("0"))
        avg_daily = total_expense / 30 if total_expense else Decimal("0")

        days_left = (end - start).days +1
        forecast_expense = avg_daily * days_left


        stmt = select(
            func.sum(Transaction.amount).filter(Transaction.kind == "income").label("income"),
            func.sum(Transaction.amount).filter(Transaction.kind == "expense").label("expense"),
        )
        result = await self.session.execute(stmt)
        row = result.one()
        income = row.income or Decimal("0")
        expense = row.expense or Decimal("0")

        current_balance = income - expense

        return {
            "forecast": str(current_balance - forecast_expense),
            "avg_daily_expense": str(avg_daily),
            "days_left": days_left,
            "is_enough": (current_balance - forecast_expense) > 0,
        }


    async def savings_plan(
            self, target_amount: Decimal, target_date: date
    ) -> dict:
        today = date.today()
        if target_date <= today:
            return {"error": "target_date must be in the future"}

        # 1. Текущий баланс (income - expense за всё время)
        stmt = select(
            func.sum(Transaction.amount).filter(Transaction.kind == "income").label("income"),
            func.sum(Transaction.amount).filter(Transaction.kind == "expense").label("expense"),
        )
        result = await self.session.execute(stmt)
        row = result.one()
        income_total = row.income or Decimal("0")
        expense_total = row.expense or Decimal("0")
        current = income_total - expense_total

        need = target_amount - current
        if need <= 0:
            return {
                "message": "Goal already achieved",
                "current": str(current),
                "target": str(target_amount),
            }

        # 2. Сколько месяцев осталось
        days_left = (target_date - today).days
        months_left = max(int(days_left / 30), 1)

        # 3. Ежемесячный взнос
        monthly_saving = need / Decimal(months_left)

        # 4. Средний месячный доход за 3 месяца
        three_months_ago = today - timedelta(days=90)
        stmt_income = select(func.sum(Transaction.amount)).where(
            Transaction.kind == "income",
            Transaction.occurred_on >= three_months_ago,
            Transaction.occurred_on <= today,
        )
        result_income = await self.session.execute(stmt_income)
        total_income_3m = result_income.scalar() or Decimal("0")
        avg_monthly_income = total_income_3m / Decimal("3")

        # 5. Выполнимо ли?
        is_feasible = monthly_saving <= avg_monthly_income * Decimal("0.5")

        return {
            "target": str(target_amount),
            "current": str(current),
            "need": str(need),
            "months_left": months_left,
            "monthly_saving": str(monthly_saving),
            "avg_monthly_income": str(avg_monthly_income),
            "is_feasible": is_feasible,
        }







