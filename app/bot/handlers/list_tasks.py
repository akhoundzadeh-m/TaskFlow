from app.config import logger, TASK_PER_PAGE

from app.services.user_service import get_timezone
from app.services.task_service import list_tasks, get_today_tasks

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)
from telebot.async_telebot import AsyncTeleBot

from zoneinfo import ZoneInfo

import asyncio

def build_tasks_page(
        tasks: list[dict[str, object]],
        filter: str,
        requested_page: int,
        timezone: str = "UTC"
) -> tuple[str, InlineKeyboardMarkup]:
    offset = requested_page * TASK_PER_PAGE
    markup = InlineKeyboardMarkup(row_width=1)
    msg = f"{filter.capitalize()} tasks. PAGE {requested_page + 1}\n\n"

    for i, task in enumerate(tasks[:TASK_PER_PAGE]):
        task_number = i + offset + 1
        due_at = task["due_at"]
        deadline = (
            due_at.astimezone(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")
            if due_at is not None
            else "No Deadline"
        )
        msg = msg + (
            f"{task_number}. {task.get('title')}\n"
            f"{task.get('status')} . {task.get('priority')} priority\n"
            f"{deadline}\n\n"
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
            "Couldn't retrieve your tasks. Please try again later."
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

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                telegram_id=telegram_id
            )

        except Exception:
            logger.exception("Couldn't retrieve the user's timezone to display tasks list for user %s.", telegram_id)
            await bot.send_message(
                message.chat.id,
                "Couldn't load your timezone to display the tasks list. Please try again later.",
            )
            return

        msg, markup = build_tasks_page(
            tasks=task_list,
            filter=status or "all",
            requested_page=0,
            timezone=timezone
        )

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Task list retrieve successfully, but failed to send reply message.")


async def callback_navigate_task_page(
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
        if task_filter not in ("all", "pending", "completed", "today"):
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
        if task_filter == "today":
            task_list = await asyncio.to_thread(
                get_today_tasks,
                telegram_id=call.from_user.id,
                limit=TASK_PER_PAGE+1,
                offset=requested_page * TASK_PER_PAGE
            )

        else:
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

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                telegram_id=call.from_user.id
            )

        except Exception:
            logger.exception("Couldn't retrieve the user's timezone to display tasks list for user %s.", call.from_user.id)
            await bot.send_message(
                call.message.chat.id,
                "Couldn't load your timezone to display the tasks list. Please try again later.",
            )
            return

        msg, markup = build_tasks_page(
            tasks=task_list,
            filter=task_filter,
            requested_page=requested_page,
            timezone=timezone
        )

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
            logger.exception("Task list retrieve successfully, but failed to send reply message.")


async def command_pending(message: Message, bot: AsyncTeleBot) -> None:
    await command_tasks(message, bot, status="pending")


async def command_completed(message: Message, bot: AsyncTeleBot) -> None:
    await command_tasks(message, bot, status="completed")
