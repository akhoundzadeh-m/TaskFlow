from app.config import VALID_PRIORITIES, VALID_STATUS

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

class TaskValidationError(ValueError):
    pass

class ReminderValidationError(ValueError):
    pass


def validate_title(title: str) -> str:
    if not isinstance(title, str):
        raise TaskValidationError("Title must be a string.")

    title = title.strip()

    if not title:
        raise TaskValidationError("Title cannot be empty.")

    if len(title) > 255:
        raise TaskValidationError("Title cannot exceed 255 characters.")

    return title


def validate_description(description: str) -> str:
    if not isinstance(description, str):
        raise TaskValidationError("Description must be a string.")

    description = description.strip()

    if len(description) > 2000:
        raise TaskValidationError("description cannot exceed 2000 characters.")

    return description


def validate_priority(priority: str) -> str:
    if not isinstance(priority, str):
        raise TaskValidationError("Priority must be a string.")

    priority = priority.lower().strip()

    if priority not in VALID_PRIORITIES:
        raise TaskValidationError("Priority must be \"low\", \"medium\", or \"high\".")

    return priority


def validate_datetime(date: datetime) -> datetime:
    if not isinstance(date, datetime):
        raise TaskValidationError("date must be a datetime.")

    if date.tzinfo is None or date.utcoffset() is None:
        raise TaskValidationError("date must include timezone information.")

    date = date.astimezone(timezone.utc)

    if date <= datetime.now(timezone.utc):
        raise TaskValidationError("date must be in the future.")

    return date


def validate_status(status: str) -> str:
    if not isinstance(status, str):
        raise TaskValidationError("Status must be a string.")

    status = status.lower().strip()

    if status not in VALID_STATUS:
        raise TaskValidationError("Status must be \"pending\" or \"completed\"")

    return status


def validate_timezone(timezone: str) -> str:
    if not isinstance(timezone, str):
        raise ZoneInfoNotFoundError("Timezone must be a string.")

    try:
        timezone = ZoneInfo(timezone.strip())
        return timezone.key

    except (ZoneInfoNotFoundError, ValueError):
        raise ZoneInfoNotFoundError("Invalid timezone.")