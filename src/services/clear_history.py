"""Clear conversation history command handler."""
import logging

from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger("NoteX.ClearHistory")


async def clear_history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Clear the user's conversation memory (the agent thread checkpoints)."""
    user = update.effective_user
    logger.info(f"Clearing history for user {user.id} ({user.username})")

    agent = context.application.bot_data["agent"]
    try:
        await agent.checkpointer.adelete_thread(str(user.id))
    except Exception as e:
        logger.error(f"Failed to clear thread for {user.id}: {e}", exc_info=True)
        await update.message.reply_text("❌ Не удалось очистить историю. Попробуйте позже.")
        return

    await update.message.reply_text(
        "🗑️ История разговора очищена!\n\n"
        "Я больше не помню наши предыдущие сообщения."
    )
    logger.info(f"History cleared for user {user.id}")
