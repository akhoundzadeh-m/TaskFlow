from app.config import API_TOKEN

from app.bot.handlers.start import command_start, command_help

from app.db.database import initialize_database

from telebot.async_telebot import AsyncTeleBot
import asyncio


def register_handlers(bot: AsyncTeleBot) -> None:
    bot.register_message_handler(command_start, commands=["start"], pass_bot=True)
    bot.register_message_handler(command_help, commands=["help"], pass_bot=True)

def initialize_bot() -> AsyncTeleBot:
    bot = AsyncTeleBot(API_TOKEN)
    register_handlers(bot)

    return bot

if __name__ == "__main__":
    initialize_database()
    bot = initialize_bot()

    asyncio.run(bot.polling())