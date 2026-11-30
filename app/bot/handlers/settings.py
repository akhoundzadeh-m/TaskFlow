from app.config import logger

from app.bot.states import EditSettingStates
from app.services.user_service import get_timezone, set_timezone
from app.services.validators import validate_timezone

from telebot.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)

from telebot.async_telebot import AsyncTeleBot
from telebot.states.asyncio.context import StateContext

from zoneinfo import ZoneInfoNotFoundError

import asyncio

async def command_settings(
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
            message.from_user.id,
        )

    except Exception:
        logger.exception("timezone retrieval failed.")
        await bot.send_message(
            message.chat.id,
            "Couldn't retrieve your data. Please try again later."
        )
        return

    try:
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton(
                text="Timezone",
                callback_data=f"edit:timezone"
            )
        )

        msg = f"Timezone: {timezone}\n"

        await bot.send_message(
            message.chat.id,
            msg,
            reply_markup=markup
        )

    except Exception:
        logger.exception("User data retrieved successfully, but failed to send reply message.")


async def callback_edit_timezone(
        call: CallbackQuery,
        bot: AsyncTeleBot
) -> None:
    await bot.answer_callback_query(call.id)

    if not isinstance(call.message, Message):
        return

    try:
        parts = (call.data or "").split(":")

        if len(parts) != 2 or parts != ["edit", "timezone"]:
            raise ValueError("Invalid callback format.")

    except ValueError:
        await bot.send_message(
            call.message.chat.id,
            "This task button is invalid"
        )
        return

    try:
        await bot.set_state(
            user_id=call.from_user.id,
            state=EditSettingStates.timezone,
            chat_id=call.message.chat.id
        )

        await bot.edit_message_text(
            text="Enter an IANA timezone name, such as Asia/Tehran. Use /cancel to stop.",
            chat_id=call.message.chat.id,
            message_id=call.message.id
        )

    except Exception:
        logger.exception("Couldn't start timezone editing for user %s.", call.from_user.id)
        await bot.send_message(
            call.message.chat.id,
            "Couldn't start editing the timezone. Please try again or use /cancel."
        )
        return


async def receive_edit_timezone(
        message: Message,
        bot: AsyncTeleBot,
        state: StateContext
) -> None:
    if message.from_user is None:
        await bot.send_message(
            message.chat.id,
            "I couldn't identify your account. Please try in a private chat."
        )
        return

    try:
        timezone = validate_timezone(message.text)

    except ZoneInfoNotFoundError as error:
        await bot.send_message(message.chat.id, str(error))
        return

    try:
        updated = await asyncio.to_thread(
            set_timezone,
            telegram_id=message.from_user.id,
            timezone=timezone
        )

    except Exception:
        logger.exception("Couldn't save the new timezone.")
        await bot.send_message(
            message.chat.id,
            "Couldn't save the timezone. Please try again or use /cancel."
        )
        return

    if not updated:
        try:
            await bot.delete_state(message.from_user.id, chat_id=message.chat.id)
        except Exception:
            logger.exception(
                "User %s was not found, but timezone edit cleanup failed.",
                message.from_user.id,
            )

        try:
            await bot.send_message(
                message.chat.id,
                "Use /start to register before changing your timezone.",
            )
        except Exception:
            logger.exception(
                "Couldn't send timezone registration guidance to user %s.",
                message.from_user.id,
            )
        return

    try:
        await bot.delete_state(message.from_user.id, chat_id=message.chat.id)

    except Exception:
        logger.exception("Timezone updated for user %s, but edit cleanup failed.", message.from_user.id)

    try:
        await bot.send_message(
            message.chat.id,
            "Timezone updated successfully."
        )

    except Exception:
        logger.exception("Timezone updated for user %s, but failed to send reply message.", message.from_user.id)
