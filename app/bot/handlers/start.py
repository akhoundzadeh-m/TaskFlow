from app.config import responses

from telebot.types import Message
from telebot.async_telebot import AsyncTeleBot

from app.services.user_service import register_user

import asyncio

async def command_start(message: Message, bot: AsyncTeleBot):
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try /start in a private chat."
        )
        return

    try:
        await asyncio.to_thread(
            register_user,
            telegram_id=message.from_user.id,
            username=message.from_user.username
        )

    except Exception:
        await bot.send_message(
            message.chat.id,
            "Registration failed. Please try /start again later."
        )
        return

    await bot.send_message(
        message.chat.id,
        text=responses["start"],
        parse_mode="Markdown"
    )

async def command_help(message: Message, bot: AsyncTeleBot):
    await bot.send_message(message.chat.id, text=responses["help"], parse_mode="Markdown")