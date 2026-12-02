from app.config import VALID_PRIORITIES, logger

from app.bot.states import AddTaskStates

from app.services.user_service import get_timezone
from app.services.task_service import create_task
from app.services.validators import (
    TaskValidationError, validate_title, validate_description, validate_priority, validate_datetime
)

from telebot.types import (
    Message, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
)
from telebot.async_telebot import AsyncTeleBot
from telebot.states.asyncio.context import StateContext

from datetime import datetime
from zoneinfo import ZoneInfo

import asyncio

def parse_datetime(text: str, timezone_name: str = "UTC") -> datetime:
    try:
        local_time = datetime.strptime(
            text.strip(),
            "%Y-%m-%d %H:%M"
        )

    except ValueError as error:
        raise TaskValidationError(
            "Use YYYY-MM-DD HH:MM, for example 2026-12-01 18:30."
        ) from error

    aware_time = local_time.replace(
        tzinfo=ZoneInfo(timezone_name)
    )

    return validate_datetime(aware_time)


async def command_add(message: Message, bot: AsyncTeleBot) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    await bot.set_state(
        user_id=message.from_user.id,
        state=AddTaskStates.title,
        chat_id=message.chat.id
    )

    markup = ReplyKeyboardMarkup(
        resize_keyboard=True,
        input_field_placeholder="Enter task title",
        force_reply=True
    )
    markup.add(KeyboardButton("cancel"))

    await bot.send_message(
        message.chat.id,
        "Enter the task title. Use /cancel to stop.",
        reply_markup=markup
    )


async def receive_title(message: Message, bot: AsyncTeleBot, state: StateContext) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        title = message.text
        title = validate_title(title)
        await state.add_data(title=title)

        await state.set(AddTaskStates.description)

        markup = ReplyKeyboardMarkup(
            resize_keyboard=True,
            input_field_placeholder="Enter task description",
            force_reply=True
        )
        markup.add(KeyboardButton("skip"), KeyboardButton("cancel"))

        await bot.send_message(
            message.chat.id,
            "Enter the task description. Type \"skip\" to continue without description or Use /cancel to stop.",
            reply_markup=markup
        )

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except Exception:
        logger.exception("Failed while processing the task title.")
        await bot.send_message(
            message.chat.id,
            "task creation failed. Please try again later."
        )
        return


async def receive_description(message: Message, bot: AsyncTeleBot, state: StateContext) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        description = message.text
        if description.lower().strip() == "skip":
            description = None
        else:
            description = validate_description(description)

        await state.add_data(description=description)

        await state.set(AddTaskStates.priority)

        markup = ReplyKeyboardMarkup(
            resize_keyboard=True,
            input_field_placeholder="Enter task priority",
            force_reply=True,
            row_width=3
        )
        markup.add(*[KeyboardButton(priority) for priority in VALID_PRIORITIES])
        markup.add(KeyboardButton("cancel"))

        await bot.send_message(
            message.chat.id,
            "Choose the task priority. Use /cancel to stop.",
            reply_markup=markup
        )

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except Exception:
        logger.exception("Failed while processing the task description.")
        await bot.send_message(
            message.chat.id,
            "task creation failed. Please try again later."
        )
        return


async def receive_priority(message: Message, bot: AsyncTeleBot, state: StateContext) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        priority = message.text
        priority = validate_priority(priority)

        await state.add_data(priority=priority)

        await state.set(AddTaskStates.deadline)

        markup = ReplyKeyboardMarkup(
            resize_keyboard=True,
            input_field_placeholder="Enter task deadline",
            force_reply=True,
        )
        markup.add(KeyboardButton("skip"), KeyboardButton("cancel"))

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                message.from_user.id
            )

        except Exception:
            logger.exception("Couldn't retrieve timezone for user %s during deadline input.", message.from_user.id)
            await bot.send_message(
                message.chat.id,
                "task creation failed. Please try again later.",
            )
            return

        await state.add_data(deadline_timezone=timezone)

        await bot.send_message(
            message.chat.id,
            f"Enter the deadline as YYYY-MM-DD HH:MM.\ntimezone: {timezone}\n"
            "Example: 2026-12-01 18:30\nType \"skip\" to continue without deadline. Use /cancel to stop.",
            reply_markup=markup
        )

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except Exception:
        logger.exception("Failed while processing the task priority.")
        await bot.send_message(
            message.chat.id,
            "task creation failed. Please try again later."
        )
        return


async def receive_deadline(message: Message, bot: AsyncTeleBot, state: StateContext) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        deadline = message.text
        if deadline.lower().strip() == "skip":
            deadline = None
        else:
            try:
                async with state.data() as data:
                    timezone = data["deadline_timezone"]

            except Exception:
                logger.exception("Couldn't read the deadline prompt timezone for user %s.", message.from_user.id)
                await bot.send_message(
                    message.chat.id,
                    "Couldn't restore the deadline timezone. Use /cancel, then /add to start again.",
                )
                return

            deadline = parse_datetime(deadline, timezone_name=timezone)

        async with state.data() as data:
            title=data.get("title")
            description=data.get("description")
            priority=data.get("priority")

        task_id = await asyncio.to_thread(
            create_task,
            telegram_id=message.from_user.id,
            title=title,
            description=description,
            priority=priority,
            due_at=deadline
        )

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    except Exception:
        logger.exception("Task creation failed.")
        await bot.send_message(
            message.chat.id,
            "task creation failed. Please try again later."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, message.chat.id)

    except Exception:
        logger.exception(
            "Task %s was saved, but conversation cleanup failed.", task_id
        )
        return

    try:
        msg = (
            f"Task created successfully.\n"
            f"Task ID: {task_id}\n"
            f"Title: {title}\n"
            f"Description: {'No Description' if description == None else description}\n"
            f"Priority: {priority}\n"
            f"Deadline: {'No Deadline' if deadline == None else deadline.astimezone(ZoneInfo(timezone))}"
        )
        
        await bot.send_message(message.chat.id, text=msg, reply_markup=ReplyKeyboardRemove())

    except Exception:
        logger.exception(
            "Task %s was saved, but confirmation delivery failed.", task_id
        )
