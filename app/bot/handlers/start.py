from app.config import responses

from telebot.types import Message, ReplyKeyboardRemove
from telebot.async_telebot import AsyncTeleBot

from app.services.user_service import register_user

import asyncio

async def command_start(message: Message, bot: AsyncTeleBot) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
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

async def command_help(message: Message, bot: AsyncTeleBot) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return
    
    await bot.send_message(message.chat.id, text=responses["help"], parse_mode="Markdown")


async def command_cancel(message: Message, bot: AsyncTeleBot) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    cancelled = await bot.delete_state(
        user_id=message.from_user.id,
        chat_id=message.chat.id
    )

    await bot.send_message(
        message.chat.id,
        "Operation cancelled." if cancelled else "No active operation.",
        reply_markup=ReplyKeyboardRemove()
    )