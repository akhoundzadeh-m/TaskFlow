from app.config import logger

from app.bot.states import SetReminderStates, EditReminderStates

from app.services.user_service import get_timezone
from app.services.task_service import get_task, complete_task, delete_task
from app.services.reminder_service import create_reminder, get_reminder, edit_reminder, delete_reminder
from app.services.validators import TaskValidationError, ReminderValidationError
from app.bot.handlers.list_tasks import command_tasks
from app.bot.handlers.add_task import parse_datetime

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
)

from telebot.async_telebot import AsyncTeleBot
from telebot.states.asyncio.context import StateContext

from zoneinfo import ZoneInfo

import asyncio

def build_task_view(
        task: dict[str, object],
        cur_page: int = 0,
        task_filter: str = "all",
        timezone: str = "UTC"
) -> tuple[str, InlineKeyboardMarkup]:
    description = task["description"] or "No description"
    due_at = task["due_at"]
    deadline = (
        f"{due_at.astimezone(ZoneInfo(timezone)):%Y-%m-%d %H:%M} {timezone}"
        if due_at is not None
        else "No deadline"
    )

    msg = (
        f"Task #{task.get('id')}\n\n"
        f"{task.get('title')}\n"
        f"{'🔴 Pending' if task.get('status') == 'pending' else '🟢 Completed'}\n"
        f"Priority: {task.get('priority').capitalize()}\n"
        f"Due: {deadline}\n\n"
        f"Description: {description}\n"
    )

    markup = InlineKeyboardMarkup(row_width=2)
    keyboard_buttons = []
    if task["status"] == "pending":
        keyboard_buttons.append(
            InlineKeyboardButton(
                text="✅ Complete",
                callback_data=f"task:complete:{task.get('id')}:{task_filter}:{cur_page}"
            )
        )
    keyboard_buttons.append(
        InlineKeyboardButton(
            text="✏️ Edit",
            callback_data=f"task:edit:{task.get('id')}:{task_filter}:{cur_page}"
        )
    )
    keyboard_buttons.append(
        InlineKeyboardButton(
            text="⏰ Reminder",
            callback_data=f"task:reminder:{task.get('id')}:{task_filter}:{cur_page}"
        )
    )
    keyboard_buttons.append(
        InlineKeyboardButton(
            text="🗑️ Delete",
            callback_data=f"task:delete:{task.get('id')}:{task_filter}:{cur_page}"
        )
    )
    keyboard_buttons.append(
        InlineKeyboardButton(
            text="⬅️ Back",
            callback_data=f"task:page:{task_filter}:{cur_page}"
        )
    )

    markup.add(*keyboard_buttons)

    return msg, markup


def build_reminder_page(
        reminder: dict[str, object] | None,
        task_id: int,
        cur_page: int = 0,
        task_filter: str = "all",
        timezone: str = "UTC"
) -> tuple[str, InlineKeyboardMarkup]:
    back_callback = (
        f"reminder:page:{cur_page}"
        if task_filter == "reminders"
        else f"task:view:{task_id}:{task_filter}:{cur_page}"
    )
    if reminder is None:
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton(text="Set reminder", callback_data=f"reminder:create:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="⬅️ Back", callback_data=back_callback),
        )

        msg = "This task has no reminder."

        return msg, markup

    else:
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton(text="✏️ Edit", callback_data=f"reminder:edit:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="🗑️ Delete", callback_data=f"reminder:delete:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="⬅️ Back", callback_data=back_callback),
        )

        msg = f"Reminder: {reminder['scheduled_at'].astimezone(ZoneInfo(timezone)):%Y-%m-%d %H:%M} {timezone}"

        return msg, markup


async def callback_view_task(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)

    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["task", "view"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid."
        )
        return 

    try:
        task = await asyncio.to_thread(
            get_task,
            telegram_id=call.from_user.id,
            task_id=task_id
        )

    except TaskValidationError:
        await bot.send_message(
            call.message.chat.id,
            "This task is no longer available."
        )
        return

    except Exception:
        logger.exception("Couldn't retrieve task %s for its detail view.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't retrieve the task. Please try again later."
        )
        return

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=call.from_user.id
        )

    except Exception:
        logger.exception("Couldn't retrieve the user's timezone to display task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't load your timezone to display the task. Please try again later.",
        )
        return

    try:
        msg, markup = build_task_view(task, cur_page=cur_page, task_filter=task_filter, timezone=timezone)

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )
    
    except Exception:
        logger.exception("Task %s was retrieved, but displaying its details failed.", task_id)


async def callback_complete_task(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["task", "complete"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid."
        )
        return

    try:
        await asyncio.to_thread(
            complete_task,
            telegram_id=call.from_user.id,
            task_id=task_id
        )

    except TaskValidationError:
        await bot.send_message(
            call.message.chat.id,
            "This task is no longer available."
        )
        return

    except Exception:
        logger.exception("Couldn't update task %s status.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't update the task status. Please try again later."
        )
        return

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=call.from_user.id
        )

    except Exception:
        logger.exception("Task %s was completed, but timezone retrieval failed.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Your task was completed, but I couldn't load your timezone "
            "to display the updated task. Use /tasks to view it later.",
        )
        return

    try:
        task = await asyncio.to_thread(
            get_task,
            telegram_id=call.from_user.id,
            task_id=task_id
        )

        msg, markup = build_task_view(task, cur_page=cur_page, task_filter=task_filter, timezone=timezone)

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Task %s was completed, but refreshing its details failed.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Your task was completed, but I couldn't refresh its details. "
            "Use /tasks to view it later."
        )
        return


async def callback_delete_task(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
        
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["task", "delete"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid."
        )
        return

    try:
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton(text="Yes", callback_data=f"delete:task:confirm:{task_id}"),
            InlineKeyboardButton(text="No", callback_data=f"task:view:{task_id}:{task_filter}:{cur_page}")
        )

        await bot.edit_message_text(
            text="Are you sure you want to delete this task?",
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Couldn't display the deletion confirmation for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't display the deletion confirmation. Please try again later."
        )
        return

async def callback_delete_task_confirm(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
            
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) != 4 or parts[:3] != ["delete", "task", "confirm"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[3])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        await asyncio.to_thread(
            delete_task,
            telegram_id=call.from_user.id,
            task_id=task_id
        )

    except TaskValidationError:
        await bot.send_message(
            call.message.chat.id,
            "This task is no longer available."
        )
        return

    except Exception:
        logger.exception("Couldn't delete task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't delete the task. Please try again later."
        )
        return

    try:
        await bot.delete_message(
            call.message.chat.id,
            call.message.id
        )

    except Exception:
        logger.exception(
            "Deletion request for task %s finished, but removing its view message failed.",
            task_id,
        )

    await command_tasks(
        message=call.message,
        bot=bot,
        telegram_id=call.from_user.id
    )

    
async def callback_reminder_task(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["task", "reminder"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today", "reminders"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid."
        )
        return

    try:
        reminder = await asyncio.to_thread(
            get_reminder,
            telegram_id=call.from_user.id,
            task_id=task_id,
        )

    except Exception:
        logger.exception("Couldn't retrieve reminder for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't retrieve the reminder. Please try again later."
        )
        return

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=call.from_user.id
        )

    except Exception:
        logger.exception("Couldn't retrieve the user's timezone to display reminder for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't load your timezone to display the reminder. Please try again later.",
        )
        return

    try:
        msg, markup = build_reminder_page(
            reminder,
            task_id=task_id,
            cur_page=cur_page,
            task_filter=task_filter,
            timezone=timezone
        )

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Reminder for task %s retrieved successfully, but displaying it failed.", task_id)


async def callback_set_reminder(
        call: CallbackQuery,
        bot: AsyncTeleBot,
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["reminder", "create"]:
            raise ValueError("Invalid callback format.")
        
        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today", "reminders"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            call.from_user.id
        )

    except Exception:
        logger.exception("Couldn't retrieve timezone for user %s during reminder input.", call.from_user.id)
        await bot.send_message(
            call.message.chat.id,
            "Setting reminder failed. Please try again later.",
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=SetReminderStates.scheduled_at,
            chat_id=call.message.chat.id
        )

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            task_id=task_id,
            task_filter=task_filter,
            page=cur_page,
            reminder_timezone=timezone
        )

        await bot.edit_message_text(
            text=f"Enter reminder as YYYY-MM-DD HH:MM.\ntimezone: {timezone}\n"
            "Example: 2026-12-01 18:30\n\nUse /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception("Couldn't start setting reminder for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start setting the reminder. Please try again or use /cancel."
        )
        return


async def receive_reminder(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        scheduled_at = message.text

        async with state.data() as data:
            timezone = data["reminder_timezone"]

    except Exception:
        logger.exception("Couldn't read the reminder prompt timezone for user %s.", message.from_user.id)
        await bot.send_message(
            message.chat.id,
            "Couldn't restore the reminder timezone. Please try again or Use /cancel.",
        )
        return

    try:
        scheduled_at = parse_datetime(scheduled_at, timezone_name=timezone)

        async with state.data() as data:
            task_id = data["task_id"]
            page = data.get("page", 0)
            task_filter = data.get("task_filter", "all")

        reminder_id = await asyncio.to_thread(
            create_reminder,
            telegram_id=message.from_user.id,
            task_id=task_id,
            scheduled_at=scheduled_at
        )

        reminder = {
            "id": reminder_id,
            "task_id": task_id,
            "scheduled_at": scheduled_at,
        }

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except ReminderValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except Exception:
        logger.exception("Reminder setup failed.")
        await bot.send_message(
            message.chat.id,
            "Reminder setup failed. Please try again later."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, message.chat.id)

    except Exception:
        logger.exception(
            "Reminder %s was saved, but conversation cleanup failed.", reminder_id
        )
        return

    try:
        await bot.send_message(
            message.chat.id,
            "Reminder created successfully.",
            reply_markup=ReplyKeyboardRemove()
        )

        msg, markup = build_reminder_page(
            reminder,
            task_id,
            cur_page=page,
            task_filter=task_filter,
            timezone=timezone
        )

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )
        
    except Exception:
        logger.exception(
            "Reminder %s was saved, but confirmation delivery failed.", reminder_id
        )


async def callback_edit_reminder(
        call: CallbackQuery,
        bot: AsyncTeleBot,
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["reminder", "edit"]:
            raise ValueError("Invalid callback format.")
        
        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today", "reminders"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return
    
    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            call.from_user.id
        )

    except Exception:
        logger.exception("Couldn't retrieve timezone for user %s during reminder editing.", call.from_user.id)
        await bot.send_message(
            call.message.chat.id,
            "Editing reminder failed. Please try again later.",
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=EditReminderStates.scheduled_at,
            chat_id=call.message.chat.id
        )

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            task_id=task_id,
            task_filter=task_filter,
            page=cur_page,
            reminder_timezone=timezone
        )

        await bot.edit_message_text(
            text=f"Enter new reminder as YYYY-MM-DD HH:MM.\ntimezone: {timezone}\n"
            "Example: 2026-12-01 18:30\n\nUse /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception("Couldn't start editing reminder for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start editing the reminder. Please try again or use /cancel."
        )
        return

async def receive_edit_reminder(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        scheduled_at = message.text

        async with state.data() as data:
            timezone = data["reminder_timezone"]

    except Exception:
        logger.exception("Couldn't read the reminder prompt timezone for user %s.", message.from_user.id)
        await bot.send_message(
            message.chat.id,
            "Couldn't restore the reminder timezone. Please try again or Use /cancel.",
        )
        return

    try:
        scheduled_at = parse_datetime(scheduled_at, timezone_name=timezone)

        async with state.data() as data:
            task_id = data["task_id"]
            page = data.get("page", 0)
            task_filter = data.get("task_filter", "all")

        reminder = await asyncio.to_thread(
            edit_reminder,
            telegram_id=message.from_user.id,
            task_id=task_id,
            scheduled_at=scheduled_at
        )

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except ReminderValidationError:
        await bot.delete_state(message.from_user.id, message.chat.id)
        await bot.send_message(message.chat.id, "This reminder no longer available.")
        return

    except Exception:
        logger.exception("Couldn't save the edited reminder.")
        await bot.send_message(
            message.chat.id,
            "Couldn't save the edited reminder. Please try again or use /cancel."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, message.chat.id)

    except Exception:
        logger.exception(
            "Reminder %s was edited, but conversation cleanup failed.", reminder["id"]
        )
        return

    try:
        msg, markup = build_reminder_page(
            reminder,
            task_id=task_id,
            cur_page=page,
            task_filter=task_filter,
            timezone=timezone
        )

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )
    except Exception:
        logger.exception(
            "Reminder %s was edited, but confirmation delivery failed.", reminder["id"]
        )


async def callback_delete_reminder(
        call: CallbackQuery,
        bot: AsyncTeleBot,
) -> None:
    await bot.answer_callback_query(call.id)
        
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["reminder", "delete"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today", "reminders"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton(text="Yes", callback_data=f"delete:reminder:confirm:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="No", callback_data=f"task:reminder:{task_id}:{task_filter}:{cur_page}")
        )

        await bot.edit_message_text(
            text="Are you sure you want to delete this reminder?",
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Couldn't display the deletion confirmation for reminder of task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't display the deletion confirmation. Please try again later."
        )
        return


async def callback_delete_reminder_confirm(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
            
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 6) or parts[:3] != ["delete", "reminder", "confirm"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[3])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[4] if len(parts) == 6 else "all"
        if task_filter not in ("all", "pending", "completed", "today", "reminders"):
            raise ValueError("Invalid task filter.")
        cur_page = int(parts[5]) if len(parts) == 6 else 0
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        await asyncio.to_thread(
            delete_reminder,
            telegram_id=call.from_user.id,
            task_id=task_id
        )

    except ReminderValidationError:
        await bot.send_message(
            call.message.chat.id,
            "This reminder is no longer available."
        )
        return

    except Exception:
        logger.exception("Couldn't delete reminder for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't delete the reminder. Please try again later."
        )
        return

    try:
        markup = None
        if task_filter == "reminders":
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(
                text="Back to reminders",
                callback_data=f"reminder:page:{cur_page}",
            ))
        await bot.edit_message_text(
            text="Reminder deleted successfully.",
            reply_markup=markup,
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception(
            "Deletion request for reminder of task %s finished, but removing its view message failed.",
            task_id,
        )
