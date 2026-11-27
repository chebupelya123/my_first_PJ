from fastapi import FastAPI

from finance_planner.api.health import router as health_router

app = FastAPI(title="Finance Planner")
app.include_router(health_router)
