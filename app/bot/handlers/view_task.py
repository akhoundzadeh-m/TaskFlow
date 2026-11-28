from app.config import logger

from app.services.task_service import get_task, complete_task, delete_task
from app.services.validators import TaskValidationError
from app.bot.handlers.list_tasks import command_tasks

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)

from telebot.async_telebot import AsyncTeleBot

import asyncio

def build_task_view(
        task: dict[str, object],
        cur_page: int = 0,
        task_filter: str = "all",
) -> tuple[str, InlineKeyboardMarkup]:
    description = task["description"] or "No description"
    due_at = task["due_at"]
    deadline = (
        due_at.strftime("%Y-%m-%d %H:%M UTC")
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
            callback_data=f"task:reminder:{task.get('id')}"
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
        if task_filter not in ("all", "pending", "completed"):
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
        logger.exception("Failed to retrieve task from callback.")
        await bot.send_message(
            call.message.chat.id,
            "Couldn't retrieve the task. Please try again later."
        )
        return

    try:
        msg, markup = build_task_view(task, cur_page=cur_page, task_filter=task_filter)

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )
    
    except Exception:
        logger.exception("Task lisk retrieve successfully, but failed to send reply message.")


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
        if task_filter not in ("all", "pending", "completed"):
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
        task = await asyncio.to_thread(
            get_task,
            telegram_id=call.from_user.id,
            task_id=task_id
        )

        msg, markup = build_task_view(task, cur_page=cur_page, task_filter=task_filter)

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Task status successfully updated, but couldn't send the updated information.")
        await bot.send_message(
            call.message.chat.id,
            "Task status updated successfully."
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
        if task_filter not in ("all", "pending", "completed"):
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
            InlineKeyboardButton(text="Yes", callback_data=f"delete:confirm:{task_id}"),
            InlineKeyboardButton(text="No", callback_data=f"task:view:{task_id}:{task_filter}:{cur_page}")
        )

        await bot.edit_message_text(
            text="Are you sure you want to delete this task?",
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Couldn't send delete confirmation message.")
        await bot.send_message(
            call.message.chat.id,
            "Couldn't delete the task. Please try again later."
        )
        return

async def callback_delete_confirm(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
            
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) != 3 or parts[:2] != ["delete", "confirm"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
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
        logger.exception("Couldn't delete task %s view message.", task_id)

    await command_tasks(
        message=call.message,
        bot=bot,
        telegram_id=call.from_user.id
    )

    