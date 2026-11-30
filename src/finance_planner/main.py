from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from finance_planner.api.analytics import router as analytics_router
from finance_planner.api.budgets import router as budget_router
from finance_planner.api.health import router as health_router
from finance_planner.api.transactions import router as transactions_router
from finance_planner.api.vault import router as vault_router
from finance_planner.services.exceptions import (
    BudgetAlreadyExistsError,
    BudgetNotFoundError,
    TransactionNotFoundError,
)
from finance_planner.services.secret_service import (
    InvalidMasterPasswordError,
    SecretKeyNotFoundError,
)

app = FastAPI(title="Finance Planner")


@app.exception_handler(TransactionNotFoundError)
async def transaction_not_found_handler(
    request: Request, exc: TransactionNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Transaction {exc.tx_id} not found"},
    )

@app.exception_handler(BudgetNotFoundError)
async def budget_not_found_handler(
    request: Request, exc: BudgetNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Budget {exc.budget_id} not found"},
    )
@app.exception_handler(BudgetAlreadyExistsError)
async def budget_already_exists_handler(
    request: Request, exc: BudgetAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": f"Budget for {exc.category} in {exc.month:%Y-%m} already exists"},
    )

@app.exception_handler(InvalidMasterPasswordError)
async def invalid_master_password_handler(request,exc) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid Master Password"},
    )

@app.exception_handler(SecretKeyNotFoundError)
async def secret_key_not_found_handler(request,exc) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": f"Secret {exc.arg[0]} not found"})


app.include_router(health_router)
app.include_router(transactions_router)

app.include_router(budget_router)

app.include_router(analytics_router)
app.include_router(vault_router)
