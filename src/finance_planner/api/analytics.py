from datetime import date

from fastapi import APIRouter, Depends, Query

from finance_planner.api.dependencies import get_analytics_service
from finance_planner.schemas.analytics import BalancePoint, CategorySum, PeriodComparison
from finance_planner.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/by-category", response_model=list[CategorySum])
async def get_by_category(
        start: date = Query(...),
        end: date = Query(...),
        service: AnalyticsService = Depends(get_analytics_service)
) -> list[CategorySum]:
    result = await service.sum_by_category(start, end)
    return [CategorySum(category=cat, total=total) for cat, total in result.items()]

@router.get("/by-period", response_model=list[PeriodComparison])
async def get_by_period(
        start_a: date = Query(...),
        end_a: date = Query(...),
        start_b: date = Query(...),
        end_b: date = Query(...),
        service: AnalyticsService = Depends(get_analytics_service)
) -> list[PeriodComparison]:
    result = await service.compare_periods(start_a, end_a, start_b, end_b)
    return [
        PeriodComparison(category=cat, total_a=a, total_b=b)
        for cat, (a, b) in result.items()
    ]

@router.get("/by-balance", response_model=list[BalancePoint])
async def get_by_balance(
        start: date = Query(...),
        end: date = Query(...),
        service: AnalyticsService = Depends(get_analytics_service)
) -> list[BalancePoint]:
    result = await service.balance_over_time(start, end)
    return [BalancePoint(month=month, balance=balance) for month, balance in result.items()]
