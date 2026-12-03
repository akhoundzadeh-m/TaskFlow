from app.config import logger, TASK_PER_PAGE

from app.services.user_service import get_timezone
from app.services.task_service import get_today_tasks

from app.bot.handlers.list_tasks import build_tasks_page

from telebot.types import Message

from telebot.async_telebot import AsyncTeleBot

import asyncio

async def command_today(
        message: Message,
        bot: AsyncTeleBot,
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        task_list = await asyncio.to_thread(
            get_today_tasks,
            telegram_id=message.from_user.id,
            limit=TASK_PER_PAGE+1,
            offset=0
        )

    except Exception:
        logger.exception("Today tasks list retrieval failed.")
        await bot.send_message(
            message.chat.id,
            "Couldn't retrieve your today tasks list. Please try again later."
        )
        return

    try:
        if not task_list:
            await bot.send_message(
                message.chat.id,
                "You have no tasks for today."
            )
            return

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                telegram_id=message.from_user.id
            )

        except Exception:
            logger.exception("Couldn't retrieve the user's timezone to display today tasks list for user %s.", message.from_user.id)
            await bot.send_message(
                message.chat.id,
                "Couldn't load your timezone to display the today tasks list. Please try again later.",
            )
            return

        msg, markup = build_tasks_page(
            tasks=task_list,
            filter="today",
            requested_page=0,
            timezone=timezone
        )

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Today tasks lisk retrieve successfully, but failed to send reply message.")