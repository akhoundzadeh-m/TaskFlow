from app.db.models import Task

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from datetime import datetime

class _Unset:
    pass

UNSET = _Unset()

class TaskRepository:
    def __init__(self, session: Session) -> None:
        self.session = session


    def get_by_id(
            self,
            user_id: int,
            task_id: int
    ) -> Task | None:
        statement = select(Task).where(
            Task.id == task_id,
            Task.user_id == user_id
        )
        return self.session.scalar(statement)


    def create(
            self,
            user_id: int,
            title: str,
            description: str | None = None,
            status: str = "pending",
            priority: str = "low",
            due_at: datetime | None = None
    ) -> Task:
        task = Task(
            user_id=user_id,
            title=title,
            description=description,
            status=status,
            priority=priority,
            due_at=due_at
        )
        self.session.add(task)
        self.session.flush()
        return task


    def list_for_user(
            self,
            user_id: int,
            status: str | None = None,
            limit: int = None,
            offset: int = 0
    ) -> list[Task]:
        statement = (
            select(Task)
            .where(Task.user_id == user_id)
            .order_by(Task.created_at.asc(), Task.id.asc())
            .offset(offset)
            .limit(limit)
        )

        if status is not None:
            statement = statement.where(Task.status == status)

        return list(self.session.scalars(statement))


    def list_today(
            self,
            user_id: int,
            start_utc: datetime,
            end_utc: datetime,
            limit: int | None = None,
            offset: int = 0
    ) -> list[Task]:
        statement = (
            select(Task)
            .where(Task.user_id == user_id, Task.status == "pending", Task.due_at >= start_utc, Task.due_at < end_utc)
            .order_by(Task.due_at.asc(), Task.id.asc())
            .offset(offset)
            .limit(limit)
        )

        return list(self.session.scalars(statement))


    def update(
            self,
            user_id: int,
            task_id: int,
            title: str | _Unset = UNSET,
            description: str | None | _Unset = UNSET,
            status: str | _Unset = UNSET,
            priority: str | _Unset = UNSET,
            due_at: datetime | None | _Unset = UNSET,
            completed_at: datetime | None | _Unset = UNSET,
    ) -> Task | None:
        task = self.get_by_id(user_id, task_id)

        if task is None:
            return None

        updates = {
            "title": title,
            "description": description,
            "status": status,
            "priority": priority,
            "due_at": due_at,
            "completed_at": completed_at
        }

        for field, value in updates.items():
            if value is not UNSET:
                setattr(task, field, value)

        self.session.flush()
        return task


    def delete(
            self,
            user_id: int,
            task_id: int
    ) -> bool:
        task = self.get_by_id(user_id, task_id)

        if task is None:
            return False

        self.session.delete(task)
        self.session.flush()
        return True


    def count_by_status(
            self,
            user_id: int,
    ) -> dict[str, int]:
        statement = (
            select(Task.status, func.count(Task.id))
            .where(Task.user_id == user_id)
            .group_by(Task.status)
        )

        return dict(self.session.execute(statement).all())
