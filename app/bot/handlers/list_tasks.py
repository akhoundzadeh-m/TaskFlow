from app.config import logger, TASK_PER_PAGE

from app.services.task_service import list_tasks

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)
from telebot.async_telebot import AsyncTeleBot

import asyncio

def build_tasks_page(
        tasks: list[dict[str, object]],
        filter: str,
        requested_page: int
) -> tuple[str, InlineKeyboardMarkup]:
    offset = requested_page * TASK_PER_PAGE
    markup = InlineKeyboardMarkup(row_width=1)
    msg = f"{filter.capitalize()} tasks. PAGE {requested_page + 1}\n\n"

    for i, task in enumerate(tasks[:TASK_PER_PAGE]):
        task_number = i + offset + 1
        msg = msg + (
            f"{task_number}. {task.get('title')}\n"
            f"{task.get('status')} . {task.get('priority')} priority\n"
            f"{'No Deadline' if task.get('due_at') == None else task.get('due_at')}\n\n"
        )

        markup.add(
            InlineKeyboardButton(
                text=f"{task_number}. {task.get('title')[:50]}",
                callback_data=f"task:view:{task.get('id')}:{filter}:{requested_page}"
            )
        )

    navigation = []
    
    if requested_page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Previous",
                callback_data=f"task:page:{filter}:{requested_page - 1}"
            )
        )

    if len(tasks) > TASK_PER_PAGE:
        navigation.append(
            InlineKeyboardButton(
                text="Next ➡️",
                callback_data=f"task:page:{filter}:{requested_page + 1}"
            )
        )

    if navigation:
        markup.row(*navigation)


    return msg, markup


async def command_tasks(
        message: Message,
        bot: AsyncTeleBot,
        telegram_id: int | None = None,
        status: str | None = None,
) -> None:
    if telegram_id is None:
        if message.from_user is None:
            await bot.send_message(
                message.chat.id,
                "I couldn't identify your account. Please try in a private chat."
            )
            return

        telegram_id = message.from_user.id

    try:
        task_list = await asyncio.to_thread(
            list_tasks,
            telegram_id=telegram_id,
            status=status,
            limit=TASK_PER_PAGE+1,
            offset=0
        )

    except Exception:
        logger.exception("Task list retrieval failed.")
        await bot.send_message(
            message.chat.id,
            "I couldn't retrieve your tasks. Please try again later."
        )
        return

    try:
        if not task_list:
            await bot.send_message(
                message.chat.id,
                "You have no tasks. Use /add to create one."
                if status is None
                else f"You have no {status} tasks."
            )
            return

        msg, markup = build_tasks_page(
            tasks=task_list,
            filter=status or "all",
            requested_page=0
        )

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Task lisk retrieve successfully, but failed to send reply message.")


async def callback_navigate_page(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)

    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (3, 4) or parts[:2] != ["task", "page"]:
            raise ValueError("Invalid callback format.")

        task_filter = parts[2] if len(parts) == 4 else "all"
        if task_filter not in ("all", "pending", "completed"):
            raise ValueError("Invalid task filter.")

        requested_page = int(parts[-1])

        if requested_page < 0:
            raise ValueError("Page must be non-negative")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid"
        )
        return

    try:
        task_list = await asyncio.to_thread(
            list_tasks,
            telegram_id=call.from_user.id,
            status=None if task_filter == "all" else task_filter,
            limit=TASK_PER_PAGE+1,
            offset=requested_page * TASK_PER_PAGE
        )
    except Exception:
        logger.exception("Task list retrieval failed.")
        await bot.send_message(
            call.message.chat.id,
            "I couldn't retrieve your tasks. Please try again later."
        )
        return

    try:
        if not task_list:
            await bot.send_message(
                call.message.chat.id,
                "This page is empty."
            )
            return

        msg, markup = build_tasks_page(
            tasks=task_list,
            filter=task_filter,
            requested_page=requested_page
        )

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
            logger.exception("Task lisk retrieve successfully, but failed to send reply message.")

    

async def command_pending(message: Message, bot: AsyncTeleBot) -> None:
    await command_tasks(message, bot, status="pending")


async def command_completed(message: Message, bot: AsyncTeleBot) -> None:
    await command_tasks(message, bot, status="completed")
