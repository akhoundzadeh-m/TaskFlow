import asyncio

from telebot.async_telebot import AsyncTeleBot
from telebot.types import Message

from app.config import logger
from app.services.task_service import get_task_stats
from app.services.validators import TaskValidationError


async def command_stats(message: Message, bot: AsyncTeleBot) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat.",
        )
        return

    try:
        stats = await asyncio.to_thread(get_task_stats, message.from_user.id)
    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return
    except Exception:
        logger.exception("Couldn't retrieve task statistics.")
        await bot.send_message(
            message.chat.id,
            "Couldn't retrieve your statistics. Please try again later.",
        )
        return

    text = (
        "Your current task statistics\n\n"
        f"Total: {stats['total']}\n"
        f"Completed: {stats['completed']}\n"
        f"Pending: {stats['pending']}\n\n"
        f"Completion rate: {stats['completion_rate']:.1f}%\n\n"
        "Deleted tasks are excluded."
    )
    try:
        await bot.send_message(message.chat.id, text)
    except Exception:
        logger.exception("Couldn't send task statistics.")
