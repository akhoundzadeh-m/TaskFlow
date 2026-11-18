from app.config import logger

from app.db.database import SessionFactory
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.task_repository import TaskRepository

from app.services.validators import (
    TaskValidationError, validate_title, validate_description, validate_priority, validate_due_at
)

from datetime import datetime

def create_task(
        telegram_id: int,
        title: str,
        description: str | None = None,
        priority: str = "low",
        due_at: datetime | None = None
) -> int:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            title = validate_title(title)
            if description is not None:
                description = validate_description(description)
            priority = validate_priority(priority)
            if due_at is not None:
                due_at = validate_due_at(due_at)

            task_repo = TaskRepository(session)
            task = task_repo.create(
                user_id=user.id,
                title=title,
                description=description,
                priority=priority,
                due_at=due_at
            )
            task_id = task.id

    except Exception:
        logger.exception("Task creation failed.")
        raise

    else:
        logger.info("Task creation completed successfully.")
        return task_id

    