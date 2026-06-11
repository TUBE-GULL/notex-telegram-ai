"""Voice message handler for Telegram bot."""
import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

from llm.openrouter import llm
from llm.promt import VOICE_PROMT
from agent.graph import run_agent
from agent.memory_agent import schedule_memory_update
from services.chat import _register_user

logger = logging.getLogger("NoteX.Voice")


async def handle_voice_transcribe_only(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Transcribe a voice/audio message and run it through the agent."""
    user = update.effective_user
    voice = update.message.voice or update.message.audio

    logger.info(f"[VOICE] from {user.id} ({user.username}), duration: {getattr(voice, 'duration', '?')}s")

    status_msg = None
    try:
        await update.message.chat.send_action("typing")
        status_msg = await update.message.reply_text("🎤 Обрабатываю голосовое сообщение...")

        voice_file = await context.bot.get_file(voice.file_id)
        voice_bytes = await voice_file.download_as_bytearray()
        logger.info(f"Downloaded {len(voice_bytes)} bytes, transcribing...")

        await status_msg.edit_text("🔊 Распознаю речь...")
        transcribed_text = await llm.audio(
            audio_bytes=bytes(voice_bytes),
            filename=f"voice_{voice.file_id}.ogg",
            language="ru",
            prompt=VOICE_PROMT,
        )
        logger.info(f"Transcribed: {len(transcribed_text)} chars")

        await status_msg.delete()
        status_msg = None

        await asyncio.to_thread(_register_user, user)

        agent = context.application.bot_data["agent"]
        reply_text = await run_agent(agent, transcribed_text, user.id)

        await update.message.reply_text(reply_text)
        logger.info(f"Voice processed for {user.id}")

        # Update long-term memory in the background (non-blocking).
        schedule_memory_update(user.id, transcribed_text, reply_text)

    except Exception as e:
        logger.error(f"Error transcribing voice: {e}", exc_info=True)
        if status_msg is not None:
            try:
                await status_msg.delete()
            except Exception:
                pass
        await update.message.reply_text(
            "❌ Извините, произошла ошибка при распознавании речи.\n"
            "Попробуйте ещё раз или отправьте текстовое сообщение."
        )
