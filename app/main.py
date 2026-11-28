from app.config import API_TOKEN

from app.bot.states import AddTaskStates

from app.bot.handlers.start import command_start, command_help, command_cancel
from app.bot.handlers.add_task import (
    command_add, receive_title, receive_description, receive_priority, receive_deadline
)
from app.bot.handlers.list_tasks import command_tasks, callback_navigate_page
from app.bot.handlers.view_task import (
    callback_view_task, callback_complete_task, callback_delete_task, callback_delete_confirm
)

from app.db.database import initialize_database

from telebot.async_telebot import AsyncTeleBot
from telebot.states.asyncio.middleware import StateMiddleware
from telebot.asyncio_filters import StateFilter
from telebot.asyncio_storage import StateMemoryStorage

import asyncio


def register_handlers(bot: AsyncTeleBot) -> None:
    # Commands
    bot.register_message_handler(command_start, commands=["start"], pass_bot=True)
    bot.register_message_handler(command_help, commands=["help"], pass_bot=True)
    bot.register_message_handler(command_cancel, commands=["cancel"], pass_bot=True)
    bot.register_message_handler(command_add, commands=["add"], pass_bot=True)
    bot.register_message_handler(command_tasks, commands=["tasks"], pass_bot=True)

    # Callbacks
    bot.register_callback_query_handler(
        callback_navigate_page,
        func=lambda call: call.data is not None and call.data.startswith("task:page:"),
        pass_bot=True
    )
    bot.register_callback_query_handler(
        callback_view_task,
        func=lambda call: call.data is not None and call.data.startswith("task:view:"),
        pass_bot=True
    )
    bot.register_callback_query_handler(
        callback_complete_task,
        func=lambda call: call.data is not None and call.data.startswith("task:complete:"),
        pass_bot=True
    )
    bot.register_callback_query_handler(
        callback_delete_task,
        func=lambda call: call.data is not None and call.data.startswith("task:delete:"),
        pass_bot=True
    )
    bot.register_callback_query_handler(
        callback_delete_confirm,
        func=lambda call: call.data is not None and call.data.startswith("delete:confirm:"),
        pass_bot=True
    )

    # Messages
    bot.register_message_handler(
        command_cancel, 
        state="*",
        content_types=["text"],
        func=lambda message: message.text.lower().strip() == "cancel",
        pass_bot=True
    )
    bot.register_message_handler(
        receive_title,
        state=AddTaskStates.title,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True
    )
    bot.register_message_handler(
        receive_description,
        state=AddTaskStates.description,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True
    )
    bot.register_message_handler(
            receive_priority,
            state=AddTaskStates.priority,
            content_types=["text"],
            func=lambda message: not message.text.startswith("/"),
            pass_bot=True
        )
    bot.register_message_handler(
            receive_deadline,
            state=AddTaskStates.deadline,
            content_types=["text"],
            func=lambda message: not message.text.startswith("/"),
            pass_bot=True
        )

def initialize_bot() -> AsyncTeleBot:
    bot = AsyncTeleBot(API_TOKEN, state_storage=StateMemoryStorage())
    bot.setup_middleware(StateMiddleware(bot))
    bot.add_custom_filter(StateFilter(bot))
    register_handlers(bot)

    return bot

if __name__ == "__main__":
    initialize_database()
    bot = initialize_bot()

    asyncio.run(bot.polling())