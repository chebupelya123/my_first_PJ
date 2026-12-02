from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance_planner.models.schedule import Event


class ScheduleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find_free_slots(
            self,
            day:date,
            work_start:time = time(9,0),
            work_end:time = time(18,0),
            buffer_minutes:int =15) -> list[tuple[time, time]]:
        stmt = select(Event).where(Event.day == day).order_by(Event.start_time)
        result = await self.session.execute(stmt)
        events = result.scalars().all()

        slots: list[tuple[time, time]] = []
        current = work_start

        for event in events:
            # buffer перед событием
            event_start_dt = datetime.combine(day, event.start_time)
            buffer_before = (event_start_dt - timedelta(minutes=buffer_minutes)).time()

            # если есть место между current и buffer_before
            if current < buffer_before:
                slots.append((current, buffer_before))

            # current = max(current, event_end + buffer)
            event_end_dt = datetime.combine(day, event.end_time)
            buffer_after = (event_end_dt + timedelta(minutes=buffer_minutes)).time()
            current = max(current, buffer_after)

        # последнее окно до work_end
        if current < work_end:
            slots.append((current, work_end))

        return slots






