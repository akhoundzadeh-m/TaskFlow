from app.db.models import Reminder

from sqlalchemy import select
from sqlalchemy.orm import Session

from datetime import datetime

from app.db.repositories.task_repository import _Unset, UNSET

class ReminderRepository:
    def __init__(self, session: Session) -> None:
        self.session = session


    def get_by_task_id(
            self,
            task_id: int,
    ) -> Reminder | None:
        statement = select(Reminder).where(
            Reminder.task_id == task_id,
        )
        return self.session.scalar(statement)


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