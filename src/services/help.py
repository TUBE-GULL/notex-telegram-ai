from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from core.logger import logging

logger = logging.getLogger("NoteX-help")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    user = update.effective_user

    help_text = (
        "ℹ️ <b>Помощь по боту NoteX</b>\n\n"
        "Я умный помощник для управления вашими задачами, покупками и идеями! 🤖\n\n"
        "<b>📋 Что я умею:</b>\n"
        "• Создавать задачи с датами (сегодня, завтра, в пятницу)\n"
        "• Вести список покупок\n"
        "• Сохранять ваши идеи\n"
        "• Запоминать последние 10 диалогов\n\n"
        "<b>💬 Примеры:</b>\n"
        "• \"Добавь дело на субботу - записать песню\"\n"
        "• \"Добавь в покупки молоко и хлеб\"\n"
        "• \"У меня идея - создать канал на YouTube\"\n"
        "• \"Покажи дела на неделю\"\n\n"
        "<b>⚙️ Команды:</b>\n"
        "/start - Начать работу\n"
        "/help - Эта справка\n"
        "/about - О боте и создателе\n"
        "/clear - Очистить историю разговора\n\n"
        "🎤 Можно отправлять голосовые сообщения!"
    )

    await update.message.reply_text(help_text, parse_mode='HTML')
    logger.info(f"Пользователь {user.id} ({user.username}) /help")
