from app.db.models import Reminder

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User, Task

from datetime import datetime

from app.db.repositories.task_repository import _Unset, UNSET

class ReminderRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def mark_sent(self, reminder_id: int, sent_at: datetime) -> bool:
        reminder = self.session.get(Reminder, reminder_id)
        if reminder is None:
            return False

        reminder.sent_at = sent_at
        self.session.flush()
        return True


    def get_by_task_id(
            self,
            task_id: int,
    ) -> Reminder | None:
        statement = select(Reminder).where(
            Reminder.task_id == task_id,
        )
        return self.session.scalar(statement)


    def list_for_user(
            self,
            user_id: int,
            now: datetime,
            limit: int | None = None,
            offset: int = 0,
    ) -> list[dict[str, object]]:
        statement = (
            select(
                Reminder.id, Reminder.task_id, Reminder.scheduled_at, Task.title
            )
            .join(Task, Reminder.task_id == Task.id)
            .where(
                Task.user_id == user_id,
                Reminder.scheduled_at > now,
                Reminder.sent_at.is_(None),
                Task.status == "pending",
            )
            .order_by(Reminder.scheduled_at.asc(), Reminder.id.asc())
            .offset(offset)
            .limit(limit)
        )

        rows = self.session.execute(statement).mappings()
        return [dict(row) for row in rows]


    def create(
            self,
            task_id: int,
            scheduled_at: datetime,
    ) -> Reminder:
        reminder = Reminder(
            task_id=task_id,
            scheduled_at=scheduled_at,
        )
        self.session.add(reminder)
        self.session.flush()
        return reminder


    def update(
            self,
            task_id: int,
            scheduled_at: datetime | _Unset = UNSET,
            sent_at: datetime | None | _Unset = UNSET,
    ) -> Reminder | None:
        reminder = self.get_by_task_id(task_id)

        if reminder is None:
            return None

        updates = {
            "scheduled_at": scheduled_at,
            "sent_at": sent_at,
        }

        for field, value in updates.items():
            if value is not UNSET:
                setattr(reminder, field, value)

        self.session.flush()
        return reminder


    def delete(
            self,
            task_id: int,
    ) -> bool:
        reminder = self.get_by_task_id(task_id)

        if reminder is None:
            return False

        self.session.delete(reminder)
        self.session.flush()
        return True


    def list_due(
            self,
            now: datetime,
            limit: int = 100,
    ) -> list[dict[str, object]]:
        statement = select(
            Reminder.id, Reminder.task_id, Task.title, User.telegram_id
        ).join(
            Task, Reminder.task_id == Task.id
        ).join(
            User, Task.user_id == User.id
        ).where(
            Reminder.scheduled_at <= now,
            Reminder.sent_at.is_(None),
            Task.status == "pending",
        ).order_by(
            Reminder.scheduled_at.asc()
        ).limit(
            limit
        )

        rows = self.session.execute(statement).mappings()
        return [dict(row) for row in rows]
