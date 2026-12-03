import subprocess
import sys

import httpx
from nicegui import ui

from finance_planner.ui.analytics_tab import render_analytics_tab
from finance_planner.ui.vault_tab import render_vault_tab

API_BASE = "http://127.0.0.1:8000"


async def fetch_transactions() -> list[dict]:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.get("/transactions")
        response.raise_for_status()
        return response.json()

async def create_transaction(payload: dict) -> dict:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.post("/transactions", json=payload)
        response.raise_for_status()
        return response.json()

async def render_transactions_tab() -> None:
    with ui.card():
        ui.label("Новая транзакция")
        amount = ui.number("Сумма", value=0.0, format="%.2f")
        kind = ui.select(["income", "expense"], label="Тип", value="expense")
        category = ui.input("Категория")
        account = ui.select(["cash", "card"], label="Счёт", value="card")
        occurred_on = ui.input("Дата (YYYY-MM-DD)", value="2025-01-01")

        async def on_create() -> None:
            payload = {
                "amount": str(amount.value),
                "kind": kind.value,
                "category": category.value,
                "comment": None,
                "account": account.value,
                "occurred_on": occurred_on.value,
            }
            try:
                await create_transaction(payload)
                ui.notify("Создано", type="positive")
            except httpx.HTTPError as e:
                ui.notify(f"Ошибка: {e}", type="negative")

        ui.button("Создать", on_click=on_create)


async def fetch_budgets() -> list[dict]:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.get("/budgets")
        response.raise_for_status()
        return response.json()


async def create_budget(payload: dict) -> dict:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.post("/budgets", json=payload)
        response.raise_for_status()
        return response.json()

@ui.refreshable
async def budgets_table() -> None:
    budgets = await fetch_budgets()
    ui.table(columns=[
        {"name": "id", "label": "ID", "field": "id"},
        {"name": "category", "label": "Категория", "field": "category"},
        {"name": "month", "label": "Месяц", "field": "month"},
        {"name": "amount", "label": "Сумма", "field": "amount"},
    ], rows=budgets
    )


async def render_budgets_tab() -> None:
    with ui.card():
        ui.label("Новый бюджет")
        category = ui.input("Категория")
        amount = ui.number("Сумма", value=0.0, format="%.2f")
        year = ui.number("Год", value=2025, format="%d")
        month_num = ui.select(list(range(1, 13)), label="Месяц", value=1)

        async def on_create() -> None:
            month_str = f"{int(year.value):04d}-{int(month_num.value):02d}-01"
            payload = {
                "category": category.value,
                "month": month_str,
                "amount": str(amount.value),
            }
            try:
                await create_budget(payload)
                ui.notify("Создано", type="positive")
            except httpx.HTTPError as e:
                ui.notify(f"Ошибка: {e}", type="negative")
        ui.button("Создать", on_click=on_create)
    await budgets_table()





@ui.page("/")
async def index() -> None:
    ui.label("Finance Planner").classes("text-2xl font-bold")

    with ui.tabs().classes("w-full") as tabs:
        tab_ops = ui.tab("Операции")
        tab_budgets = ui.tab("Бюджеты")
        tab_analytics = ui.tab("Аналитика")
        tab_vault = ui.tab("Блокнот")

    with ui.tab_panels(tabs, value=tab_ops).classes("w-full"):
        with ui.tab_panel(tab_ops):
            await render_transactions_tab()

        with ui.tab_panel(tab_budgets):
            await render_budgets_tab()

        with ui.tab_panel(tab_analytics):
            await render_analytics_tab()

        with ui.tab_panel(tab_vault):
            await render_vault_tab()

if __name__ in {"__main__", "__mp_main__"}:
    api_process = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "finance_planner.main:app",
        "--host", "127.0.0.1", "--port", "8001",
    ])
    try:
        ui.run(native=True, port=8080)
    finally:
        api_process.terminate()
