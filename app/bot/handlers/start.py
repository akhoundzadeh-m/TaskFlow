from app.config import responses

from telebot.types import Message
from telebot.async_telebot import AsyncTeleBot

async def command_start(message: Message, bot: AsyncTeleBot):
    await bot.send_message(message.chat.id, text=responses["start"], parse_mode="Markdown")

async def command_help(message: Message, bot: AsyncTeleBot):
    await bot.send_message(message.chat.id, text=responses["help"], parse_mode="Markdown")