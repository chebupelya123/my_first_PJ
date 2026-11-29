import httpx
import plotly.graph_objects as go
from nicegui import ui

API_BASE="http://127.0.0.1:8000"


async def fetch_by_category(start: str, end: str) -> list[dict]:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.get(f"/analytics/by-category?start={start}&end={end}")
        response.raise_for_status()
        return response.json()
async def fetch_by_balance(start:str, end:str) -> list[dict]:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.get(f"/analytics/by-balance?start={start}&end={end}")
        response.raise_for_status()
        return response.json()
async def fetch_by_period(start_a:str,end_a:str,start_b:str,end_b:str) -> list[dict]:
    async with httpx.AsyncClient(base_url=API_BASE) as client:
        response = await client.get(
            f"/analytics/by-period?start_a={start_a}&end_a={end_a}"
            f"&start_b={start_b}&end_b={end_b}"
        )
        response.raise_for_status()
        return response.json()

async def render_analytics_tab() -> None:
    with ui.row():
        start = ui.input("Начало (YYYY-MM-DD)", value="2025-01-01")
        end = ui.input("Конец (YYYY-MM-DD)", value="2025-01-31")

    @ui.refreshable
    async def refresh_all() -> None:
        by_category = await fetch_by_category(start.value, end.value)
        if by_category:
            ui.plotly(go.Figure(data=[go.Pie(
                labels=[row["category"] for row in by_category],
                values=[float(row["total"]) for row in by_category],)]))
        else:
            ui.label("Нет данных за период")

        by_balance = await fetch_by_balance(start.value, end.value)
        if by_balance:
            ui.plotly(go.Figure(data=[go.Scatter(
                x=[row["month"] for row in by_balance],
                y=[float(row["balance"]) for row in by_balance],
                mode="lines+markers",
            )]))
        else:
            ui.label("Нет данных за период")

    ui.button("Обновить", on_click=refresh_all.refresh)
    await refresh_all()
