from app.config import logger

from app.services.reminder_service import (
    get_due_reminders, mark_reminder_sent
)

from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from telebot.async_telebot import AsyncTeleBot

import asyncio

async def send_due_reminders(
        bot: AsyncTeleBot
) -> None:
    try:
        reminders = await asyncio.to_thread(
            get_due_reminders
        )

    except Exception:
        logger.exception("Couldn't retrieve due reminders.")
        return

    for reminder in reminders:
        reminder_id = reminder["id"]
        
        try:
            markup = InlineKeyboardMarkup()
            markup.add(
                InlineKeyboardButton(
                    text="View task",
                    callback_data=f"task:view:{reminder['task_id']}:all:0"
                )
            )
            
            await bot.send_message(
                chat_id=reminder["telegram_id"],
                text=f"Reminder: {reminder['title']}",
                reply_markup=markup
            )

        except Exception:
            logger.exception("Couldn't send reminder %s", reminder_id)

        else:
            try:
                recorded = await asyncio.to_thread(
                    mark_reminder_sent,
                    reminder_id=reminder_id,
                )
                if not recorded:
                    logger.warning(
                        "Reminder %s was delivered but no longer exists.", reminder_id
                    )

            except Exception:
                logger.exception("Couldn't update 'sent_at' for reminder %s", reminder_id)
