from app.config import logger

from app.services.user_service import get_timezone

from telebot.types import Message

from telebot.async_telebot import AsyncTeleBot

import asyncio

async def command_timezone(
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
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=message.from_user.id
        )

    except Exception:
        logger.exception("timezone retrieval failed.")
        await bot.send_message(
            message.chat.id,
            "Couldn't retrieve your timezone data. Please try again later."
        )
        return

    try:
        await bot.send_message(
            message.chat.id,
            f"Your current timezone is {timezone}.\n\nUse /settings to change your timezone."
        )

    except Exception:
        logger.exception("Timezone retrieved successfully, but failed to send reply message.")