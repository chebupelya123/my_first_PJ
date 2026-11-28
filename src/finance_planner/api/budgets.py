from fastapi import APIRouter, Depends, HTTPException, status

from finance_planner.api.dependencies import get_budget_service
from finance_planner.schemas.budget import BudgetCreate, BudgetRead
from finance_planner.services.budget_service import BudgetService

router = APIRouter(prefix="/budgets", tags=["budgets"])

@router.post("", response_model=BudgetRead, status_code=status.HTTP_201_CREATED)
async def create_budget(
    payload: BudgetCreate,
    service:BudgetService = Depends(get_budget_service),  # noqa: B008
) -> BudgetRead:
    return await service.create(payload)

@router.get("/{budget_id}", response_model=BudgetRead)
async def get_budget(
    budget_id: int,
    service: BudgetService = Depends(get_budget_service),  # noqa: B008
) -> BudgetRead:
    result = await service.get(budget_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Budget {budget_id} not found",
        )
    return result

@router.get("", response_model=list[BudgetRead])
async def list_budgets(
    service: BudgetService = Depends(get_budget_service),  # noqa: B008
) -> list[BudgetRead]:
    return await service.list_all()

@router.put("/{budget_id}", response_model=BudgetRead)
async def update_budget(
    budget_id: int,
    payload: BudgetCreate,
    service: BudgetService = Depends(get_budget_service),  # noqa: B008
) -> BudgetRead:
    return await service.update(budget_id, payload)

@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(
    budget_id: int,
    service: BudgetService = Depends(get_budget_service),  # noqa: B008
) -> None:
    await service.delete(budget_id)
