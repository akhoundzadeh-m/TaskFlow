from app.config import logger

from app.services.task_service import get_task
from app.services.validators import TaskValidationError

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)

from telebot.async_telebot import AsyncTeleBot

import asyncio

def build_task_view(
        task: dict[str, object],
        cur_page: int = 0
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
    markup.add(
        InlineKeyboardButton(
            text="✅ Complete",
            callback_data=f"task:complete:{task.get('id')}"
        ),
        InlineKeyboardButton(
            text="✏️ Edit",
            callback_data=f"task:edit:{task.get('id')}"
        ),
        InlineKeyboardButton(
            text="⏰ Reminder",
            callback_data=f"task:reminder:{task.get('id')}"
        ),
        InlineKeyboardButton(
            text="🗑️ Delete",
            callback_data=f"task:delete:{task.get('id')}"
        ),
        InlineKeyboardButton(
            text="⬅️ Back",
            callback_data=f"task:page:{cur_page}"
        )
    )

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

        if len(parts) !=4 or parts[:2] != ["task", "view"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        cur_page = int(parts[3])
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
        msg, markup = build_task_view(task, cur_page=cur_page)

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )
    
    except Exception:
        logger.exception("Task lisk retrieve successfully, but failed to send reply message.")
