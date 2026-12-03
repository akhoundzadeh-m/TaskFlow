from app.config import API_TOKEN

from app.bot.states import (
    AddTaskStates, EditTaskStates, EditSettingStates, SetReminderStates, EditReminderStates
)

from app.bot.handlers.general import command_start, command_help, command_cancel
from app.bot.handlers.settings import command_settings, callback_edit_timezone, receive_edit_timezone
from app.bot.handlers.timezone import command_timezone
from app.bot.handlers.add_task import (
    command_add, receive_title, receive_description, receive_priority, receive_deadline
)
from app.bot.handlers.list_tasks import (
    command_tasks, command_pending, command_completed, callback_navigate_task_page
)
from app.bot.handlers.view_task import (
    callback_view_task, callback_complete_task, callback_delete_task, callback_delete_task_confirm,
    callback_reminder_task, callback_set_reminder, receive_reminder, callback_edit_reminder, receive_edit_reminder,
    callback_delete_reminder, callback_delete_reminder_confirm
)
from app.bot.handlers.edit_task import (
    callback_edit_task, callback_edit_title, receive_edit_title, callback_edit_description,
    receive_edit_description, callback_edit_priority, receive_edit_priority, callback_edit_deadline, receive_edit_deadline
)
from app.bot.handlers.today import command_today
from app.bot.handlers.stats import command_stats
from app.bot.handlers.reminders import command_reminders, callback_navigate_reminder_page

from app.bot.reminder_delivery import send_due_reminders

from app.db.database import initialize_database

from telebot.async_telebot import AsyncTeleBot
from telebot.states.asyncio.middleware import StateMiddleware
from telebot.asyncio_filters import StateFilter
from telebot.asyncio_storage import StateMemoryStorage

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler


def register_handlers(bot: AsyncTeleBot) -> None:
    # Commands
    bot.register_message_handler(command_start, commands=["start"], pass_bot=True)
    bot.register_message_handler(command_help, commands=["help"], pass_bot=True)
    bot.register_message_handler(command_cancel, commands=["cancel"], pass_bot=True)

    bot.register_message_handler(command_add, commands=["add"], pass_bot=True)

    bot.register_message_handler(command_tasks, commands=["tasks"], pass_bot=True)
    bot.register_message_handler(command_pending, commands=["pending"], pass_bot=True)
    bot.register_message_handler(command_completed, commands=["completed"], pass_bot=True)
    bot.register_message_handler(command_today, commands=["today"], pass_bot=True)
    bot.register_message_handler(command_stats, commands=["stats"], pass_bot=True)

    bot.register_message_handler(command_reminders, commands=["reminders"], pass_bot=True)

    bot.register_message_handler(command_settings, commands=["settings"], pass_bot=True)
    bot.register_message_handler(command_timezone, commands=["timezone"], pass_bot=True)

    # Callbacks
    bot.register_callback_query_handler(
        callback_navigate_task_page,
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
        callback_delete_task_confirm,
        func=lambda call: call.data is not None and call.data.startswith("delete:task:confirm:"),
        pass_bot=True
    )
    bot.register_callback_query_handler(
        callback_edit_task,
        func=lambda call: call.data is not None and call.data.startswith("task:edit:"),
        pass_bot=True
    )
    bot.register_callback_query_handler(
        callback_edit_title,
        func=lambda call: call.data is not None and call.data.startswith("edit:title:"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_edit_description,
        func=lambda call: call.data is not None and call.data.startswith("edit:description:"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_edit_priority,
        func=lambda call: call.data is not None and call.data.startswith("edit:priority:"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_edit_deadline,
        func=lambda call: call.data is not None and call.data.startswith("edit:deadline:"),
        pass_bot=True,
    )

    bot.register_callback_query_handler(
        callback_edit_timezone,
        func=lambda call: call.data is not None and call.data.startswith("edit:timezone"),
        pass_bot=True,
    )

    bot.register_callback_query_handler(
        callback_reminder_task,
        func=lambda call: call.data is not None and call.data.startswith("task:reminder"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_set_reminder,
        func=lambda call: call.data is not None and call.data.startswith("reminder:create"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_edit_reminder,
        func=lambda call: call.data is not None and call.data.startswith("reminder:edit"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_delete_reminder,
        func=lambda call: call.data is not None and call.data.startswith("reminder:delete"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_delete_reminder_confirm,
        func=lambda call: call.data is not None and call.data.startswith("delete:reminder:confirm"),
        pass_bot=True,
    )
    bot.register_callback_query_handler(
        callback_navigate_reminder_page,
        func=lambda call: call.data is not None and call.data.startswith("reminder:page:"),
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
    bot.register_message_handler(
        receive_edit_title,
        state=EditTaskStates.title,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True,
        )
    bot.register_message_handler(
        receive_edit_description,
        state=EditTaskStates.description,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True,
    )
    bot.register_message_handler(
        receive_edit_priority,
        state=EditTaskStates.priority,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True,
    )
    bot.register_message_handler(
        receive_edit_deadline,
        state=EditTaskStates.deadline,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True,
    )
    bot.register_message_handler(
        receive_edit_timezone,
        state=EditSettingStates.timezone,
        content_types=["text"],
        func=lambda message: not message.text.startswith("/"),
        pass_bot=True,
    )
    bot.register_message_handler(
            receive_reminder,
            state=SetReminderStates.scheduled_at,
            content_types=["text"],
            func=lambda message: not message.text.startswith("/"),
            pass_bot=True,
        )
    bot.register_message_handler(
            receive_edit_reminder,
            state=EditReminderStates.scheduled_at,
            content_types=["text"],
            func=lambda message: not message.text.startswith("/"),
            pass_bot=True,
        )
    

def initialize_bot() -> AsyncTeleBot:
    bot = AsyncTeleBot(API_TOKEN, state_storage=StateMemoryStorage())
    bot.setup_middleware(StateMiddleware(bot))
    bot.add_custom_filter(StateFilter(bot))
    register_handlers(bot)

    return bot


async def main() -> None:
    initialize_database()
    bot = initialize_bot()

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        send_due_reminders,
        trigger="interval",
        seconds=30,
        kwargs={"bot": bot},
        id="deliver_reminders",
        max_instances=1,
        coalesce=True
    )
    scheduler.start()

    try:
        await bot.polling()
    finally:
        scheduler.shutdown(wait=False)
        await bot.close_session()

if __name__ == "__main__":
    asyncio.run(main())
