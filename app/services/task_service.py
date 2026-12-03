from app.config import logger

from app.db.database import SessionFactory
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.task_repository import TaskRepository, _Unset, UNSET

from app.services.validators import (
    TaskValidationError, validate_title, validate_description, validate_priority, validate_datetime, validate_status
)

from datetime import datetime, timezone, time, timedelta
from zoneinfo import ZoneInfo


def get_task_stats(telegram_id: int) -> dict[str, int | float]:
    try:
        with SessionFactory.begin() as session:
            user = UserRepository(session).get_by_telegram_id(telegram_id)
            if user is None:
                raise TaskValidationError("Use /start to register before viewing statistics.")

            counts = TaskRepository(session).count_by_status(user.id)
    except TaskValidationError:
        raise
    except Exception:
        logger.exception("Task statistics retrieval failed.")
        raise

    total = sum(counts.values())
    completed = counts.get("completed", 0)
    return {
        "total": total,
        "pending": counts.get("pending", 0),
        "completed": completed,
        "completion_rate": completed / total * 100 if total else 0.0,
    }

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
                due_at = validate_datetime(due_at)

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


def list_tasks(
        telegram_id: int,
        status: str | None = None,
        limit: int | None = None,
        offset: int = 0
) -> list[dict[str, object]]:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            if status is not None:
                status = validate_status(status)

            task_repo = TaskRepository(session)
            tasks = task_repo.list_for_user(
                user_id=user.id,
                status=status,
                limit=limit,
                offset=offset
            )

            tasks_data = []

            for task in tasks:
                due_at = task.due_at
                if due_at is not None:
                    due_at = due_at.replace(tzinfo=timezone.utc)

                completed_at = task.completed_at
                if completed_at is not None:
                    completed_at = completed_at.replace(tzinfo=timezone.utc)
                
                task_data = {
                    "id": task.id,
                    "title": task.title,
                    "description": task.description,
                    "status": task.status,
                    "priority": task.priority,
                    "due_at": due_at,
                    "completed_at": completed_at,
                }

                tasks_data.append(task_data)

    except Exception:
        logger.exception("Task list retrieval failed.")
        raise

    else:
        logger.info("Task list retrieval completed successfully.")
        return tasks_data


def get_today_tasks(
        telegram_id: int,
        limit: int | None = None,
        offset: int = 0
) -> list[dict[str, object]]:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            user_zone = ZoneInfo(user.timezone)
            today = datetime.now(user_zone).date()

            start_datetime = datetime.combine(
                today, time.min, tzinfo=user_zone
            )
            end_datetime = datetime.combine(
                today + timedelta(days=1), time.min, tzinfo=user_zone
            )

            task_repo = TaskRepository(session)
            tasks = task_repo.list_today(
                user_id=user.id,
                start_utc=start_datetime.astimezone(timezone.utc),
                end_utc=end_datetime.astimezone(timezone.utc),
                limit=limit,
                offset=offset,
            )

            tasks_data = []

            for task in tasks:
                due_at = task.due_at
                if due_at is not None:
                    due_at = due_at.replace(tzinfo=timezone.utc)

                completed_at = task.completed_at
                if completed_at is not None:
                    completed_at = completed_at.replace(tzinfo=timezone.utc)
                
                task_data = {
                    "id": task.id,
                    "title": task.title,
                    "description": task.description,
                    "status": task.status,
                    "priority": task.priority,
                    "due_at": due_at,
                    "completed_at": completed_at,
                }

                tasks_data.append(task_data)

    except Exception:
        logger.exception("Today tasks list retrieval failed.")
        raise

    else:
        logger.info("Today tasks list retrieval completed successfully.")
        return tasks_data


def get_task(telegram_id: int, task_id: int) -> dict[str, object]:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)
    
            if user is None:
                raise TaskValidationError("User does not exist.")

            if not isinstance(task_id, int):
                raise TaskValidationError("Task id must be an integer.")
    
            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(
                user_id=user.id,
                task_id=task_id
            )

            if task is None:
                raise TaskValidationError("Task does not exist.")

            due_at = task.due_at
            if due_at is not None:
                due_at = due_at.replace(tzinfo=timezone.utc)

            completed_at = task.completed_at
            if completed_at is not None:
                completed_at = completed_at.replace(tzinfo=timezone.utc)
            
            task_data = {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "due_at": due_at,
                "completed_at": completed_at,
            }
    
    except Exception:
        logger.exception("Task retrieval failed.")
        raise
    
    else:
        logger.info("Task retrieval completed successfully.")
        return task_data


def edit_task(
        telegram_id: int,
        task_id: int,
        title: str | _Unset = UNSET,
        description: str | None | _Unset = UNSET,
        priority: str | _Unset = UNSET,
        due_at: datetime | None | _Unset = UNSET
) -> dict[str, object]:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(user_id=user.id, task_id=task_id)

            if task is None:
                raise TaskValidationError("Task does not exist.")

            if title is not UNSET:
                title = validate_title(title)

            if description is not UNSET and description is not None:
                description = validate_description(description)

            if priority is not UNSET:
                priority = validate_priority(priority)

            if due_at is not UNSET and due_at is not None:
                due_at = validate_datetime(due_at)

            task = task_repo.update(
                user_id=user.id,
                task_id=task_id,
                title=title,
                description=description,
                priority=priority,
                due_at=due_at
            )

            due_at = task.due_at
            if due_at is not None:
                due_at = due_at.replace(tzinfo=timezone.utc)

            completed_at = task.completed_at
            if completed_at is not None:
                completed_at = completed_at.replace(tzinfo=timezone.utc)
            
            task_data = {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "due_at": due_at,
                "completed_at": completed_at,
            }

    except Exception:
        logger.exception("Task update failed.")
        raise

    else:
        logger.info("Task update completed successfully.")
        return task_data


def complete_task(
        telegram_id: int,
        task_id: int
) -> None:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(user_id=user.id, task_id=task_id)

            if task is None:
                raise TaskValidationError("Task does not exist.")

            if task.status == "completed":
                return

            task = task_repo.update(
                user_id=user.id,
                task_id=task_id,
                status="completed",
                completed_at=datetime.now(timezone.utc)
            )

    except Exception:
        logger.exception("Task status update failed.")
        raise

    else:
        logger.info("Task status update completed successfully.")


def delete_task(
        telegram_id: int,
        task_id: int
) -> bool:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            deleted = task_repo.delete(user_id=user.id, task_id=task_id)

    except Exception:
        logger.exception("Task deletion failed.")
        raise

    else:
        if deleted:
            logger.info("Task deletion completed successfully.")
        else:
            logger.info("Task not found for the current user.")
        return deleted
