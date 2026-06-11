from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from core.config import settings
from core.logger import logging
from core.logo import logo

from services.help import help_command
from services.start import start_command
from services.about import about_command
from services.chat import chat
from services.voice import handle_voice_transcribe_only
from services.clear_history import clear_history_command
from services.scheduler import init_scheduler

from agent.graph import build_agent
from database.base import init_db

logger = logging.getLogger("NoteX")


async def _post_init(app: Application) -> None:
    """Set up the persistent checkpointer and build the agent once the app starts."""
    logger.info("🧠 Setting up agent memory (PostgreSQL checkpointer)...")
    pool = AsyncConnectionPool(
        conninfo=settings.database_url,
        max_size=10,
        open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )
    await pool.open()

    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()  # creates checkpoint tables if missing

    app.bot_data["agent"] = build_agent(checkpointer)
    app.bot_data["checkpointer_pool"] = pool

    init_scheduler(app.bot)
    logger.info("✅ Agent ready")


async def _post_shutdown(app: Application) -> None:
    """Close the checkpointer connection pool on shutdown."""
    pool = app.bot_data.get("checkpointer_pool")
    if pool is not None:
        await pool.close()
        logger.info("Checkpointer pool closed")


def main():
    """Main bot application."""
    logger.info("📊 Initializing database...")
    init_db()
    logger.info("✅ Database initialized")

    app = (
        Application.builder()
        .token(settings.TOKEN)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )

    # Command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about_command))
    app.add_handler(CommandHandler("clear", clear_history_command))

    # Message handlers
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice_transcribe_only))
    app.add_handler(MessageHandler(filters.AUDIO, handle_voice_transcribe_only))

    logger.info("✅ Bot handlers registered")
    logo()

    logger.info("🚀 Starting bot polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
