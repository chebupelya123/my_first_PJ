# Finance Planner

## Установка
1. Установи [uv](https://docs.astral.sh/uv/).
2. `uv sync`
3. Скопируй `.env.example` → `.env`, заполни `GROQ_API_KEY`.

## Запуск
`uv run python -m finance_planner.ui.app`

## Сборка .exe
`uv run pyinstaller ...`