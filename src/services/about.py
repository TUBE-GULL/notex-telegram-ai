"""About command handler - information about the bot."""

import logging
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger("NoteX.About")


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Show information about the bot, creator and AI models.
    Command: /about
    """
    user = update.effective_user

    about_text = (
        "ℹ️ <b>О боте Test</b>\n\n"

        "<b>📱 Что это?</b>\n"
        "Test Bot - умный AI-помощник для управления задачами, "
        "покупками и идеями через естественный диалог.\n\n"

        "<b>👨‍💻 Создатель:</b>\n"
        "Telegram: @Kartmen_Bro\n\n"

        "<b>🤖 AI Модель:</b>\n"
        "• <b>GPT OSS 20b</b> - для диалогов и работы с данными\n\n"

        "<b>📊 Версия:</b> 1.0.0"
    )

    await update.message.reply_text(about_text, parse_mode='HTML')
    logger.info(f"User {user.id} ({user.username}) viewed /about")
