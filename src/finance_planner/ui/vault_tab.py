import httpx
from nicegui import ui

API_BASE_URL = "http://127.0.0.1:8000"


async def fetch_secrets() -> list[dict]:
    async with httpx.AsyncClient(base_url=API_BASE_URL) as client:
        r = await client.get("/vault/secrets")
        r.raise_for_status()
        return r.json()


async def render_vault_tab() -> None:
    state = {"master_password": None}

    @ui.refreshable
    async def content() -> None:
        if state["master_password"] is None:
            with ui.card():
                ui.label("Блокнот заблокирован")
                mp = ui.input("Мастер-пароль", password=True)

                async def unlock() -> None:
                    async with httpx.AsyncClient(base_url=API_BASE_URL) as client:
                        r = await client.post("/vault/unlock", json={"master_password": mp.value})
                    if r.status_code == 200:
                        state["master_password"] = mp.value
                        content.refresh()
                    else:
                        ui.notify("Неверный пароль", type="negative")

                ui.button("Разблокировать", on_click=unlock)
            return

        # --- разблокирован ---
        with ui.card():
            ui.label("Новый секрет")
            label = ui.input("Название")
            value = ui.input("Значение", password=True)

            async def create() -> None:
                async with httpx.AsyncClient(base_url=API_BASE_URL) as client:
                    r = await client.post("/vault/secrets", json={
                        "label": label.value,
                        "value": value.value,
                        "master_password": state["master_password"],
                    })
                if r.status_code == 201:
                    ui.notify("Создано", type="positive")
                    content.refresh()
                else:
                    ui.notify(f"Ошибка: {r.json().get('detail', r.status_code)}", type="negative")

            ui.button("Создать", on_click=create)

        # --- список секретов ---
        secrets = await fetch_secrets()
        for s in secrets:
            with ui.row():
                ui.label(s["label"])

                async def reveal(secret_id=s["id"]) -> None:
                    async with httpx.AsyncClient(base_url=API_BASE_URL) as client:
                        r = await client.post(
                            f"/vault/secrets/{secret_id}/reveal",
                            json={"master_password": state["master_password"]},
                        )
                    if r.status_code == 200:
                        ui.notify(r.json()["value"])
                    else:
                        ui.notify("Ошибка", type="negative")

                ui.button("Показать", on_click=reveal)

    await content()











