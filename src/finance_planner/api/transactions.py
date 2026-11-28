from fastapi import APIRouter, Depends, HTTPException, status

from finance_planner.api.dependencies import get_transaction_service
from finance_planner.schemas.transaction import TransactionCreate, TransactionRead
from finance_planner.services.transaction_service import TransactionService

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    payload: TransactionCreate,
    service: TransactionService = Depends(get_transaction_service),  # noqa: B008
) -> TransactionRead:
    return await service.create(payload)

@router.get("/{tx_id}", response_model=TransactionRead)
async def get_transaction(
    tx_id: int,
    service: TransactionService = Depends(get_transaction_service),  # noqa: B008
) -> TransactionRead:
    result = await service.get(tx_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction {tx_id} not found",
        )
    return result

@router.get("", response_model=list[TransactionRead])
async def list_transactions(
    service: TransactionService = Depends(get_transaction_service),  # noqa: B008
) -> list[TransactionRead]:
    return await service.list_all()

@router.put("/{tx_id}", response_model=TransactionRead)
async def update_transaction(
    tx_id: int,
    payload: TransactionCreate,
    service: TransactionService = Depends(get_transaction_service),  # noqa: B008
) -> TransactionRead:
    return await service.update(tx_id, payload)

@router.delete("/{tx_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    tx_id: int,
    service: TransactionService = Depends(get_transaction_service),  # noqa: B008
) -> None:
    await service.delete(tx_id)
