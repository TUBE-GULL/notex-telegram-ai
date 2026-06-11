from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from core.logger import logging

logger = logging.getLogger("NoteX-start")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    welcome_message = (
        f"👋 Привет, *{user.first_name}*\\!\n\n"
        f"Я *NoteX Bot* \\- твой умный AI\\-помощник для управления жизнью\\! 🤖\n\n"
        f"*🎯 Что я умею:*\n"
        f"📋 Управляю твоими задачами и делами\n"
        f"🛒 Веду список покупок\n"
        f"💡 Сохраняю твои идеи\n"
        f"🧠 Помню последние 10 наших диалогов\n"
        f"🎤 Понимаю голосовые сообщения\n\n"
        f"*💬 Попробуй написать:*\n"
        f"• \"Добавь дело на завтра \\- позвонить маме\"\n"
        f"• \"Добавь в покупки молоко и хлеб\"\n"
        f"• \"У меня идея \\- написать книгу\"\n"
        f"• \"Покажи мои дела на неделю\"\n\n"
        f"*⚙️ Полезные команды:*\n"
        f"/help \\- Подробная справка\n"
        f"/about \\- О боте и создателе\n"
        f"/clear \\- Очистить историю разговора\n\n"
        f"Просто начни общаться со мной естественным языком\\! 💬"
    )
    await update.message.reply_text(welcome_message)
    logger.info(f"Пользователь {user.id} ({user.username}) запустил бота")

