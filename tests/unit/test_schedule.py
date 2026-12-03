
from datetime import date, time

import pytest
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

import finance_planner.agents.schedule_agent.graph as schedule_graph
from finance_planner.models.base import Base
from finance_planner.models.schedule import Event
from finance_planner.services.schedule_service import ScheduleService


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:"
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    async with factory() as s:
        yield s

    await engine.dispose()


@pytest.mark.asyncio
async def test_find_free_slots(session: AsyncSession) -> None:
    day = date(2025, 1, 15)

    session.add(
        Event(
            title="Встреча",
            day=day,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
    )

    session.add(
        Event(
            title="Обед",
            day=day,
            start_time=time(14, 0),
            end_time=time(15, 0),
        )
    )

    await session.commit()

    service = ScheduleService(session)
    slots = await service.find_free_slots(day)

    assert slots == [
        (time(9, 0), time(9, 45)),
        (time(11, 15), time(13, 45)),
        (time(15, 15), time(18, 0)),
    ]


@pytest.mark.asyncio
async def test_schedule_interrupt() -> None:
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    from langgraph.types import Command

    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:"
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    # Подменяем SessionLocal только для этого теста
    original_session_local = schedule_graph.SessionLocal
    schedule_graph.SessionLocal = factory

    try:
        async with AsyncSqliteSaver.from_conn_string(
            ":memory:"
        ) as checkpointer:

            graph = schedule_graph.build_schedule_graph().compile(
                checkpointer=checkpointer
            )

            config = {
                "configurable": {
                    "thread_id": "test-1"
                }
            }

            result = await graph.ainvoke(
                {
                    "messages": [
                        HumanMessage(
                            content=(
                                "Запланируй поход в магазин "
                                "на 2025-01-15, 1 час"
                            )
                        )
                    ]
                },
                config,
            )

            assert "__interrupt__" in result

            result = await graph.ainvoke(
                Command(resume="approve"),
                config,
            )

            assert result["status"] == "approved"

    finally:
        schedule_graph.SessionLocal = original_session_local
        await engine.dispose()
