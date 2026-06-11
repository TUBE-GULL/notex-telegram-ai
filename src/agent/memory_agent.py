"""Background memory agent — maintains a compact self-editing user profile.

After each turn (asynchronously, off the user's critical path) the memory agent
receives the current profile plus the latest exchange and rewrites the profile,
merging new facts, resolving conflicts and keeping it bounded. The profile is a
single document per user stored in ``user_memory`` — no embeddings required, it
fits whole into the main agent's system prompt.
"""
import asyncio
import logging

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_deepseek import ChatDeepSeek

from core.config import settings
from database.base import SessionLocal
from database.models import UserMemory

logger = logging.getLogger("NoteX.MemoryAgent")

# Hard cap so the profile never bloats the prompt.
PROFILE_CHAR_LIMIT = 1500

# Dedicated lightweight model for memory consolidation.
_memory_model = ChatDeepSeek(
    model="deepseek-chat",
    api_key=settings.DEEPSEEK_KEY,
    temperature=0.2,
    max_tokens=800,
)

MEMORY_PROMPT = f"""Ты — модуль долговременной памяти ассистента. Твоя задача — вести
компактный портрет пользователя, который поможет ассистенту лучше помогать в будущем.

Ты получаешь ТЕКУЩИЙ ПРОФИЛЬ и НОВЫЙ ОБМЕН РЕПЛИКАМИ. Верни ОБНОВЛЁННЫЙ ПРОФИЛЬ — и больше ничего.

Правила:
- Сохраняй только устойчивые, полезные на будущее факты: предпочтения, ограничения, привычки,
  важных людей, регулярные дела, контекст жизни. НЕ записывай разовые задачи, покупки и болтовню.
- Обновляй на месте: сливай новое со старым, разрешай противоречия в пользу свежего
  (например, "бюджет 30к" → "бюджет 50к"). Не дублируй.
- Если нового полезного нет — верни профиль без изменений.
- Держи профиль СТРУКТУРНО и КОРОТКО (до {PROFILE_CHAR_LIMIT} символов). Если не влезает — сжимай,
  выкидывай наименее важное.
- Пиши на русском, по разделам. Пример структуры:

## Предпочтения
- ...
## Ограничения и здоровье
- ...
## Люди
- ...
## Привычки и регулярные дела
- ...
## Прочее важное
- ...

Если какой-то раздел пуст — опусти его."""


def load_profile(user_id: int) -> str:
    """Read the user's profile text (sync; call via asyncio.to_thread)."""
    db = SessionLocal()
    try:
        row = db.query(UserMemory).filter(UserMemory.user_id == user_id).first()
        return row.profile if row and row.profile else ""
    finally:
        db.close()


def save_profile(user_id: int, profile: str) -> None:
    """Upsert the user's profile text (sync; call via asyncio.to_thread)."""
    db = SessionLocal()
    try:
        row = db.query(UserMemory).filter(UserMemory.user_id == user_id).first()
        if row is None:
            row = UserMemory(user_id=user_id, profile=profile)
            db.add(row)
        else:
            row.profile = profile
        db.commit()
    finally:
        db.close()


async def update_memory(user_id: int, user_text: str, ai_reply: str) -> None:
    """Consolidate the latest exchange into the user's profile (background task).

    Safe to fire-and-forget: all errors are swallowed and logged so a memory
    failure never affects the user-facing conversation.
    """
    try:
        current = await asyncio.to_thread(load_profile, user_id)

        payload = (
            f"ТЕКУЩИЙ ПРОФИЛЬ:\n{current or '(пусто)'}\n\n"
            f"НОВЫЙ ОБМЕН РЕПЛИКАМИ:\n"
            f"Пользователь: {user_text}\n"
            f"Ассистент: {ai_reply}"
        )
        resp = await _memory_model.ainvoke([
            SystemMessage(content=MEMORY_PROMPT),
            HumanMessage(content=payload),
        ])
        new_profile = (resp.content or "").strip()

        if not new_profile:
            return
        if len(new_profile) > PROFILE_CHAR_LIMIT * 2:
            new_profile = new_profile[: PROFILE_CHAR_LIMIT * 2]  # safety clamp

        if new_profile != current:
            await asyncio.to_thread(save_profile, user_id, new_profile)
            logger.info(f"Profile updated for user {user_id} (len={len(new_profile)})")

    except Exception as e:
        logger.error(f"Memory update failed for user {user_id}: {e}", exc_info=True)


def schedule_memory_update(user_id: int, user_text: str, ai_reply: str) -> None:
    """Fire the memory update as a non-blocking background task."""
    asyncio.create_task(update_memory(user_id, user_text, ai_reply))
