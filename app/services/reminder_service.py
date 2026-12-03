from app.config import logger

from app.db.database import SessionFactory
from app.db.repositories.reminder_repository import ReminderRepository
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.task_repository import TaskRepository, _Unset, UNSET

from app.services.validators import (
    TaskValidationError, ReminderValidationError, validate_datetime
)

from datetime import datetime, timezone

def create_reminder(
        telegram_id: int,
        task_id: int,
        scheduled_at: datetime,
) -> int:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)
            if user is None:
                raise ReminderValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(user_id=user.id, task_id=task_id)

            if task is None:
                raise ReminderValidationError("Task does not exist.")

            scheduled_at = validate_datetime(scheduled_at)

            reminder_repo = ReminderRepository(session)
            existing = reminder_repo.get_by_task_id(task_id)

            if existing is not None:
                raise ReminderValidationError(
                    "This task already has a reminder. Use Edit to change it."
                )

            reminder = reminder_repo.create(
                task_id=task_id,
                scheduled_at=scheduled_at,
            )
            reminder_id = reminder.id

    except Exception:
        logger.exception("Reminder creation failed.")
        raise

    else:
        logger.info("Reminder creation completed successfully.")
        return reminder_id


def get_reminder(
        telegram_id: int,
        task_id: int,
) -> dict[str, object] | None:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)
            if user is None:
                raise ReminderValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(user_id=user.id, task_id=task_id)

            if task is None:
                raise ReminderValidationError("Task does not exist.")

            reminder_repo = ReminderRepository(session)
            reminder = reminder_repo.get_by_task_id(
                task_id=task_id,
            )

            if reminder is None:
                return None

            scheduled_at = reminder.scheduled_at
            if scheduled_at is not None:
                scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)

            reminder_data = {
                "id": reminder.id,
                "task_id": reminder.task_id,
                "scheduled_at": scheduled_at
            }

    except Exception:
        logger.exception("Reminder retrieval failed.")
        raise

    else:
        logger.info("Reminder retrieval completed successfully.")
        return reminder_data


def list_reminders(
        telegram_id: int,
        limit: int | None = None,
        offset: int = 0,
) -> list[dict[str, object]]:
    try:
        with SessionFactory.begin() as session:
            uesr_repo = UserRepository(session)
            user = uesr_repo.get_by_telegram_id(telegram_id)

            if user is None:
                raise TaskValidationError("User does not exist.")

            user_id = user.id

            reminder_repo = ReminderRepository(session)
            reminders = reminder_repo.list_for_user(
                user_id=user_id,
                now=datetime.now(timezone.utc),
                limit=limit,
                offset=offset,
            )

            for reminder in reminders:
                scheduled_at = reminder["scheduled_at"]
                if scheduled_at.tzinfo is None:
                    scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
                reminder["scheduled_at"] = scheduled_at

    except Exception:
        logger.exception("Reminders list retrieval failed.")
        raise

    else:
        logger.info("Reminders list retrieval completed successfully.")
        return reminders

def edit_reminder(
        telegram_id: int,
        task_id: int,
        scheduled_at: datetime | _Unset = UNSET,
) -> dict[str, object]:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)
            if user is None:
                raise ReminderValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(user_id=user.id, task_id=task_id)

            if task is None:
                raise ReminderValidationError("Task does not exist.")

            reminder_repo = ReminderRepository(session)
            reminder = reminder_repo.get_by_task_id(
                task_id=task_id,
            )

            if reminder is None:
                raise ReminderValidationError("Reminder does not exist.")

            if scheduled_at is not UNSET:
                scheduled_at = validate_datetime(scheduled_at)

            reminder = reminder_repo.update(
                task_id=task_id,
                scheduled_at=scheduled_at,
                sent_at=None if scheduled_at is not UNSET else UNSET,
            )

            scheduled_at = reminder.scheduled_at
            if scheduled_at is not None:
                scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)

            reminder_data = {
                "id": reminder.id,
                "task_id": reminder.task_id,
                "scheduled_at": scheduled_at
            }

    except Exception:
        logger.exception("Reminder update failed.")
        raise

    else:
        logger.info("Reminder update completed successfully.")
        return reminder_data


def delete_reminder(
        telegram_id: int,
        task_id: int,
) -> bool:
    try:
        with SessionFactory.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_telegram_id(telegram_id)
            if user is None:
                raise ReminderValidationError("User does not exist.")

            task_repo = TaskRepository(session)
            task = task_repo.get_by_id(user_id=user.id, task_id=task_id)

            if task is None:
                raise ReminderValidationError("Task does not exist.")

            reminder_repo = ReminderRepository(session)
            deleted = reminder_repo.delete(
                task_id=task_id,
            )

    except Exception:
        logger.exception("Reminder deletion failed.")
        raise

    else:
        if deleted:
            logger.info("Reminder deletion completed successfully.")
        else:
            logger.info("Reminder not found for the current task.")
        return deleted


def get_due_reminders() -> list[dict[str, object]]:
    try:
        with SessionFactory.begin() as session:
            reminder_repo = ReminderRepository(session)
            reminders = reminder_repo.list_due(datetime.now(timezone.utc))

    except Exception:
        logger.exception("Due reminder retrieval failed.")
        raise

    return reminders


def mark_reminder_sent(reminder_id: int) -> bool:
    try:
        with SessionFactory.begin() as session:
            reminder_repo = ReminderRepository(session)
            recorded = reminder_repo.mark_sent(
                reminder_id, datetime.now(timezone.utc)
            )
    except Exception:
        logger.exception("Couldn't record delivery for reminder %s.", reminder_id)
        raise

    return recorded
