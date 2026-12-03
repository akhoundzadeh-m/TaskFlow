from app.config import logger, TASK_PER_PAGE

from app.services.user_service import get_timezone
from app.services.reminder_service import list_reminders

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)

from telebot.async_telebot import AsyncTeleBot

from zoneinfo import ZoneInfo

import asyncio

def build_reminders_page(
        reminders: list[dict[str, object]],
        requested_page: int,
        timezone: str = "UTC"
) -> tuple[str, InlineKeyboardMarkup]:
    offset = requested_page * TASK_PER_PAGE
    markup = InlineKeyboardMarkup(row_width=1)
    msg = f"Reminders. PAGE {requested_page + 1}\n\n"

    for i, reminder in enumerate(reminders[:TASK_PER_PAGE]):
        reminder_number = i + offset + 1
        scheduled_at = reminder["scheduled_at"].astimezone(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")

        msg = msg + (
            f"{reminder_number}. {reminder.get('title')}\n"
            f"{scheduled_at}\n\n"
        )

        markup.add(
            InlineKeyboardButton(
                text=f"{reminder_number}. {reminder.get('title')[:50]}",
                callback_data=f"task:reminder:{reminder.get('task_id')}:reminders:{requested_page}"
            )
        )

    navigation = []
    
    if requested_page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Previous",
                callback_data=f"reminder:page:{requested_page - 1}"
            )
        )

    if len(reminders) > TASK_PER_PAGE:
        navigation.append(
            InlineKeyboardButton(
                text="Next ➡️",
                callback_data=f"reminder:page:{requested_page + 1}"
            )
        )

    if navigation:
        markup.row(*navigation)


    return msg, markup


async def command_reminders(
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
        reminder_list = await asyncio.to_thread(
            list_reminders,
            telegram_id=message.from_user.id,
            limit=TASK_PER_PAGE+1,
            offset=0
        )

    except Exception:
        logger.exception("Reminders list retrieval failed.")
        await bot.send_message(
            message.chat.id,
            "Couldn't retrieve your reminders. Please try again later."
        )
        return

    try:
        if not reminder_list:
            await bot.send_message(
                message.chat.id,
                "You have no reminders. Use /tasks and select a task to add one."
            )
            return

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                telegram_id=message.from_user.id
            )

        except Exception:
            logger.exception("Couldn't retrieve the user's timezone to display reminders list for user %s.", message.from_user.id)
            await bot.send_message(
                message.chat.id,
                "Couldn't load your timezone to display the reminders list. Please try again later.",
            )
            return

        msg, markup = build_reminders_page(
            reminders=reminder_list,
            requested_page=0,
            timezone=timezone,
        )

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )

    except Exception:
        logger.exception("Reminders list retrieve successfully, but failed to send reply message.")


async def callback_navigate_reminder_page(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)

    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) != 3 or parts[:2] != ["reminder", "page"]:
            raise ValueError("Invalid callback format.")

        requested_page = int(parts[-1])

        if requested_page < 0:
            raise ValueError("Page must be non-negative")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This button is invalid"
        )
        return

    try:
        reminder_list = await asyncio.to_thread(
            list_reminders,
            telegram_id=call.from_user.id,
            limit=TASK_PER_PAGE+1,
            offset=requested_page * TASK_PER_PAGE
        )
            
    except Exception:
        logger.exception("Reminders list retrieval failed.")
        await bot.send_message(
            call.message.chat.id,
            "I couldn't retrieve your reminders. Please try again later."
        )
        return

    try:
        if not reminder_list:
            await bot.send_message(
                call.message.chat.id,
                "This page is empty.",
                reply_markup=InlineKeyboardMarkup().add(
                    InlineKeyboardButton(
                        text="Back to first reminders page",
                        callback_data="reminder:page:0",
                    )
                ) if requested_page > 0 else None,
            )
            return

        try:
            timezone = await asyncio.to_thread(
                get_timezone,
                telegram_id=call.from_user.id
            )

        except Exception:
            logger.exception("Couldn't retrieve the user's timezone to display reminders list for user %s.", call.from_user.id)
            await bot.send_message(
                call.message.chat.id,
                "Couldn't load your timezone to display the reminders list. Please try again later.",
            )
            return

        msg, markup = build_reminders_page(
            reminders=reminder_list,
            requested_page=requested_page,
            timezone=timezone,
        )

        await bot.edit_message_text(
            text=msg,
            chat_id=call.message.chat.id,
            message_id=call.message.id,
            reply_markup=markup
        )

    except Exception:
            logger.exception("Reminders list retrieve successfully, but failed to send reply message.")