from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.transaction import Transaction
from finance_planner.services.analytics_service import AnalyticsService


class WeeklyReportService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.analytics = AnalyticsService(session)

    async def build_weekly_report(self, end: date | None = None) ->dict:
        end = end or date.today()
        start = end - timedelta(days=7)
        prev_start = start - timedelta(days=7)
        prev_end = start - timedelta(days=1)

        current = await self.analytics.sum_by_category(start,end)
        previous = await self.analytics.sum_by_category(prev_start,prev_end)

        stmt = select(func.sum(Transaction.amount)).where(
            Transaction.kind == "income",
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
        result = await self.session.execute(stmt)
        total_income = result.scalar() or Decimal("0")

        total_expense = sum(current.values(), Decimal("0"))
        balance = total_income - total_expense

        anomalies = []
        for cat, total in current.items():
            prev = previous.get(cat, Decimal("0"))
            if prev > 0 and total > prev * Decimal("1.5"):
                anomalies.append({
                    "category": cat,
                    "current": str(total),
                    "previous": str(prev),
                    "growth_pct": str(((total/prev -1)*100).quantize(Decimal("1"))),
                })
        return {
            "period": {"start": start.isoformat(),"end": end.isoformat()},
            "by_category": {cat: str(v) for cat, v in current.items()},
            "total_expense": str(total_expense),
            "total_income": str(total_income),
            "balance": str(balance),
            "anomalies": anomalies
        }



