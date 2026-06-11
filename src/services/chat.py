import asyncio

from telegram import Update
from telegram.ext import ContextTypes

from core.logger import logging
from agent.graph import run_agent
from agent.memory_agent import schedule_memory_update
from database.base import SessionLocal
from database.services import DatabaseService

logger = logging.getLogger("NoteX.Chat")


def _register_user(user) -> None:
    """Persist/refresh the Telegram user (runs in a worker thread)."""
    db = SessionLocal()
    try:
        DatabaseService(db).register_user(
            user_id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            username=user.username,
        )
    finally:
        db.close()


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle a text message by running it through the LangGraph agent."""
    user = update.effective_user
    text = update.message.text

    logger.info(f"Message from {user.id} ({user.username}): {text}")

    try:
        await asyncio.to_thread(_register_user, user)

        agent = context.application.bot_data["agent"]
        reply_text = await run_agent(agent, text, user.id)

        await update.message.reply_text(reply_text)
        logger.info(f"Agent response sent to {user.id}")

        # Update long-term memory in the background (non-blocking).
        schedule_memory_update(user.id, text, reply_text)

    except Exception as e:
        logger.error(f"Error in chat: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Извините, произошла ошибка при обработке сообщения.\n"
            "Попробуйте позже."
        )
