from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from finance_planner.api.health import router as health_router
from finance_planner.api.transactions import router as transactions_router
from finance_planner.services.exceptions import TransactionNotFoundError

app = FastAPI(title="Finance Planner")


@app.exception_handler(TransactionNotFoundError)
async def transaction_not_found_handler(
    request: Request, exc: TransactionNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Transaction {exc.tx_id} not found"},
    )


app.include_router(health_router)
app.include_router(transactions_router)
