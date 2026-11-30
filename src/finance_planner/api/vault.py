from fastapi import APIRouter, Depends, status

from finance_planner.api.dependencies import get_secret_service
from finance_planner.schemas.vault import (
    SecretCreate,
    SecretRead,
    SecretReveal,
    UnlockRequest,
    UnlockResponse,
)
from finance_planner.services.secret_service import SecretService

router = APIRouter(prefix="/vault", tags=["vault"])


@router.post("/unlock", response_model=UnlockResponse)
async def unlock(
        payload: UnlockRequest,
        service: SecretService = Depends(get_secret_service),
) -> UnlockResponse:
    ok = await service.unlock_or_init(payload.master_password)
    return UnlockResponse(ok=ok)

@router.get("/secrets", response_model=list[SecretRead])
async def list_secrets(
        service: SecretService = Depends(get_secret_service),
) -> list[SecretRead]:
    return await service.list_all()

@router.post("/secrets", response_model=SecretRead, status_code=status.HTTP_201_CREATED)
async def create_secret(
        payload: SecretCreate,
        service: SecretService = Depends(get_secret_service),
) -> SecretRead:
    return await service.create(payload)

@router.post("/secrets/{secret_id}/reveal", response_model=dict)
async def reveal_secret(
        secret_id: int,
        payload: SecretReveal,
        service: SecretService = Depends(get_secret_service),
) -> dict:
    value = await service.reveal(secret_id, payload.master_password)
    return {"value": value}

