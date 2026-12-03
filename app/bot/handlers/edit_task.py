from app.config import logger

from app.bot.states import EditTaskStates

from app.services.user_service import get_timezone
from app.services.task_service import edit_task
from app.services.validators import (
    TaskValidationError, validate_title, validate_description, validate_priority, validate_datetime
)
from app.bot.handlers.add_task import parse_datetime
from app.bot.handlers.view_task import build_task_view

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)

from telebot.async_telebot import AsyncTeleBot
from telebot.states.asyncio.context import StateContext

import asyncio

async def callback_edit_task(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["task", "edit"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid."
        )
        return

    try:
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton(text="Title", callback_data=f"edit:title:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="Description", callback_data=f"edit:description:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="Priority", callback_data=f"edit:priority:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="Deadline", callback_data=f"edit:deadline:{task_id}:{task_filter}:{cur_page}"),
            InlineKeyboardButton(text="⬅️ Back", callback_data=f"task:view:{task_id}:{task_filter}:{cur_page}"),
        )

        await bot.edit_message_text(
            text="What would you like to edit?",
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Couldn't display the edit menu for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't open the edit menu. Please try again later."
        )
        return


async def callback_edit_title(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["edit", "title"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=EditTaskStates.title,
            chat_id=call.message.chat.id
        )

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            task_id=task_id,
            page=cur_page,
            task_filter=task_filter,
        )

        await bot.edit_message_text(
            text="Enter new task title. use /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception("Couldn't start title editing for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start editing the title. Please try again or use /cancel."
        )
        return


async def receive_edit_title(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext,
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        title = validate_title(message.text)

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    try:
        async with state.data() as data:
            task_id = data.get("task_id")
            page = data.get("page", 0)
            task_filter = data.get("task_filter", "all")

        task = await asyncio.to_thread(
            edit_task,
            telegram_id=message.from_user.id,
            task_id=task_id,
            title=title,
        )

    except TaskValidationError:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)
        await bot.send_message(message.chat.id, "This task is no longer available.")
        return
    
    except Exception:
        logger.exception("Couldn't save the edited task title.")
        await bot.send_message(
            message.chat.id,
            "Couldn't save the title. Please try again or use /cancel."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)

    except Exception:
        logger.exception("Task %s title was saved, but edit cleanup failed.", task_id)

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=message.from_user.id
        )

    except Exception:
        logger.exception("Task %s title was saved, but timezone retrieval failed.", task_id)
        await bot.send_message(
            message.chat.id,
            "Your title was saved, but I couldn't load your timezone "
            "to display the updated task. Use /tasks to view it later.",
        )
        return

    try:
        text, markup = build_task_view(task, cur_page=page, task_filter=task_filter, timezone=timezone)
        await bot.send_message(message.chat.id, text, reply_markup=markup)

    except Exception:
        logger.exception("Task %s title was saved, but displaying it failed.", task_id)


async def callback_edit_description(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["edit", "description"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=EditTaskStates.description,
            chat_id=call.message.chat.id
        )

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            task_id=task_id,
            page=cur_page,
            task_filter=task_filter,
        )

        await bot.edit_message_text(
            text="Enter new task description. Type \"clear\" to remove the description. Use /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception("Couldn't start description editing for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start editing the description. Please try again or use /cancel."
        )
        return


async def receive_edit_description(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext,
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        description = message.text
        if description.lower().strip() == "clear":
            description = None
        else:
            description = validate_description(description)

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    try:
        async with state.data() as data:
            task_id = data.get("task_id")
            page = data.get("page", 0)
            task_filter = data.get("task_filter", "all")

        task = await asyncio.to_thread(
            edit_task,
            telegram_id=message.from_user.id,
            task_id=task_id,
            description=description,
        )

    except TaskValidationError:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)
        await bot.send_message(message.chat.id, "This task is no longer available.")
        return
    
    except Exception:
        logger.exception("Couldn't save the edited task description.")
        await bot.send_message(
            message.chat.id,
            "Couldn't save the description. Please try again or use /cancel."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)

    except Exception:
        logger.exception("Task %s description was saved, but edit cleanup failed.", task_id)

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=message.from_user.id
        )

    except Exception:
        logger.exception("Task %s description was saved, but timezone retrieval failed.", task_id)
        await bot.send_message(
            message.chat.id,
            "Your description was saved, but I couldn't load your timezone "
            "to display the updated task. Use /tasks to view it later.",
        )
        return

    try:
        text, markup = build_task_view(task, cur_page=page, task_filter=task_filter, timezone=timezone)
        await bot.send_message(message.chat.id, text, reply_markup=markup)

    except Exception:
        logger.exception("Task %s description was saved, but displaying it failed.", task_id)


async def callback_edit_priority(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["edit", "priority"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=EditTaskStates.priority,
            chat_id=call.message.chat.id
        )

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            task_id=task_id,
            page=cur_page,
            task_filter=task_filter,
        )

        await bot.edit_message_text(
            text="Enter new task priority (\"low\", \"medium\" or \"high\"). use /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id,
        )
        
    except Exception:
        logger.exception("Couldn't start priority editing for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start editing the priority. Please try again or use /cancel."
        )
        return


async def receive_edit_priority(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext,
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        priority = validate_priority(message.text)

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    try:
        async with state.data() as data:
            task_id = data.get("task_id")
            page = data.get("page", 0)
            task_filter = data.get("task_filter", "all")

        task = await asyncio.to_thread(
            edit_task,
            telegram_id=message.from_user.id,
            task_id=task_id,
            priority=priority,
        )

    except TaskValidationError:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)
        await bot.send_message(message.chat.id, "This task is no longer available.")
        return
    
    except Exception:
        logger.exception("Couldn't save the edited task priority.")
        await bot.send_message(
            message.chat.id,
            "Couldn't save the priority. Please try again or use /cancel."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)

    except Exception:
        logger.exception("Task %s priority was saved, but edit cleanup failed.", task_id)

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=message.from_user.id
        )

    except Exception:
        logger.exception("Task %s priority was saved, but timezone retrieval failed.", task_id)
        await bot.send_message(
            message.chat.id,
            "Your priority was saved, but I couldn't load your timezone "
            "to display the updated task. Use /tasks to view it later.",
        )
        return

    try:
        text, markup = build_task_view(task, cur_page=page, task_filter=task_filter, timezone=timezone)
        await bot.send_message(message.chat.id, text, reply_markup=markup)

    except Exception:
        logger.exception("Task %s priority was saved, but displaying it failed.", task_id)


async def callback_edit_deadline(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)
    
    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) not in (4, 5) or parts[:2] != ["edit", "deadline"]:
            raise ValueError("Invalid callback format.")

        task_id = int(parts[2])
        if task_id <= 0:
            raise ValueError("Invalid task ID.")

        task_filter = parts[3] if len(parts) == 5 else "all"
        if task_filter not in ("all", "pending", "completed", "today"):
            raise ValueError("Invalid task filter.")

        cur_page = int(parts[-1])
        if cur_page < 0:
            raise ValueError("Invalid page.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid."
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=EditTaskStates.deadline,
            chat_id=call.message.chat.id
        )

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            task_id=task_id,
            page=cur_page,
            task_filter=task_filter,
        )

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                call.from_user.id
            )

        except Exception:
            logger.exception("Couldn't retrieve timezone for user %s during deadline input.", call.from_user.id)
            await bot.send_message(
                call.message.chat.id,
                "Task editing failed. Please try again later.",
            )
            return

        await bot.add_data(
            user_id=call.from_user.id,
            chat_id=call.message.chat.id,
            deadline_timezone=timezone,
        )

        await bot.edit_message_text(
            text=f"Enter new deadline as YYYY-MM-DD HH:MM.\ntimezone: {timezone}\n"
            "Example: 2026-12-01 18:30\nType \"clear\" to remove the deadline. Use /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception("Couldn't start deadline editing for task %s.", task_id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start editing the deadline. Please try again or use /cancel."
        )
        return


async def receive_edit_deadline(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext,
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        deadline = message.text
        if deadline.lower().strip() == "clear":
            deadline = None
        else:
            try:
                async with state.data() as data:
                    timezone = data["deadline_timezone"]

            except Exception:
                logger.exception("Couldn't read the deadline prompt timezone for user %s.", message.from_user.id)
                await bot.send_message(
                    message.chat.id,
                    "Couldn't restore the deadline timezone. Use /cancel, then start editing again.",
                )
                return
            
            deadline = parse_datetime(deadline, timezone_name=timezone)

    except TaskValidationError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    try:
        async with state.data() as data:
            task_id = data.get("task_id")
            page = data.get("page", 0)
            task_filter = data.get("task_filter", "all")

        task = await asyncio.to_thread(
            edit_task,
            telegram_id=message.from_user.id,
            task_id=task_id,
            due_at=deadline,
        )

    except TaskValidationError:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)
        await bot.send_message(message.chat.id, "This task is no longer available.")
        return
    
    except Exception:
        logger.exception("Couldn't save the edited task deadline.")
        await bot.send_message(
            message.chat.id,
            "Couldn't save the deadline. Please try again or use /cancel."
        )
        return

    try:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)

    except Exception:
        logger.exception("Task %s deadline was saved, but edit cleanup failed.", task_id)

    try:
        timezone = await asyncio.to_thread(
            get_timezone,
            telegram_id=message.from_user.id
        )

    except Exception:
        logger.exception("Task %s deadline was saved, but timezone retrieval failed.", task_id)
        await bot.send_message(
            message.chat.id,
            "Your deadline was saved, but I couldn't load your timezone "
            "to display the updated task. Use /tasks to view it later.",
        )
        return

    try:
        text, markup = build_task_view(task, cur_page=page, task_filter=task_filter, timezone=timezone)
        await bot.send_message(message.chat.id, text, reply_markup=markup)

    except Exception:
        logger.exception("Task %s deadline was saved, but displaying it failed.", task_id)
