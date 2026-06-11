"""Scheduler for NoteX.

Two responsibilities, both on a single AsyncIOScheduler running in the bot's
event loop (so jobs can `await bot.send_message` directly — no event-loop hacks):

1. Reminder tick — every minute polls the `reminders` table and fires anything
   due. The DB is the single source of truth, so reminders survive restarts with
   no in-memory state. Recurring reminders advance their next_fire_at; one-off
   reminders are marked done.
2. Daily task summary — a cron job at 10:00 MSK listing pending todos.
"""
import logging
from datetime import datetime
from typing import List

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot
from telegram.error import TelegramError

from database.base import SessionLocal
from database.models import User, TodoItem, TodoStatusEnum, Reminder
from database.repositories import UserRepository, TodoItemRepository

logger = logging.getLogger("NoteX.Scheduler")

MSK_TZ = pytz.timezone('Europe/Moscow')
TICK_SECONDS = 60


def _now_msk_naive() -> datetime:
    return datetime.now(MSK_TZ).replace(tzinfo=None)


def _next_recurring(reminder: Reminder) -> datetime:
    """Next occurrence (naive MSK) for a recurring reminder, after now.

    Reuses APScheduler's cron math without registering a job. Returns None if the
    schedule has no future occurrence.
    """
    trigger = CronTrigger(
        minute=reminder.r_minute or 0,
        hour=reminder.r_hour or 0,
        day_of_week=reminder.r_dow,
        day=reminder.r_day,
        month=reminder.r_month,
        timezone=MSK_TZ,
    )
    nxt = trigger.get_next_fire_time(None, datetime.now(MSK_TZ))
    return nxt.replace(tzinfo=None) if nxt else None


def _reminder_body(r: Reminder) -> str:
    """Render the message text for a due reminder."""
    if r.kind == "recurring":
        return f"⏰ {r.title}"
    if r.lead_min and r.lead_min > 0:
        if r.lead_min % 1440 == 0:
            human = f"{r.lead_min // 1440} дн"
        elif r.lead_min % 60 == 0:
            human = f"{r.lead_min // 60} ч"
        else:
            human = f"{r.lead_min} мин"
        at = f" (в {r.event_at.strftime('%H:%M')})" if r.event_at else ""
        return f"⏰ Через {human}: {r.title}{at}"
    return f"⏰ Сейчас: {r.title}"


class SchedulerService:
    """Manages reminder dispatch and the daily task summary."""

    def __init__(self, bot: Bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler(timezone=MSK_TZ)
        logger.info("SchedulerService initialized")

    # ---------------- lifecycle ----------------

    def start(self):
        self.scheduler.add_job(
            self._tick, 'interval', seconds=TICK_SECONDS,
            id='reminder_tick', replace_existing=True,
        )
        self.scheduler.add_job(
            self.send_daily_reminders,
            trigger=CronTrigger(hour=10, minute=0, timezone=MSK_TZ),
            id='daily_summary', replace_existing=True,
        )
        self.scheduler.start()
        # Catch up on anything already due right away (e.g. missed while down).
        self.scheduler.add_job(self._tick, 'date', run_date=datetime.now(MSK_TZ))
        logger.info(f"Scheduler started | reminder tick every {TICK_SECONDS}s, daily summary 10:00 MSK")

    def stop(self):
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped")

    # ---------------- reminder dispatch ----------------

    async def _tick(self):
        """Poll the reminders table and fire everything due."""
        db = SessionLocal()
        try:
            now = _now_msk_naive()
            due = (
                db.query(Reminder)
                .filter(Reminder.status == "active", Reminder.next_fire_at <= now)
                .all()
            )
            for r in due:
                await self._fire(r)
            if due:
                db.commit()
                logger.info(f"Reminder tick: fired {len(due)}")
        except Exception as e:
            logger.error(f"Reminder tick error: {e}", exc_info=True)
            db.rollback()
        finally:
            db.close()

    async def _fire(self, r: Reminder):
        try:
            await self.bot.send_message(chat_id=r.user_id, text=_reminder_body(r))
        except TelegramError as e:
            logger.error(f"Failed to send reminder {r.id} to {r.user_id}: {e}")
        # Advance: recurring -> next occurrence; one-off -> done.
        if r.kind == "recurring":
            nxt = _next_recurring(r)
            if nxt:
                r.next_fire_at = nxt
            else:
                r.status = "done"
        else:
            r.status = "done"

    # ---------------- daily task summary ----------------

    async def send_daily_reminders(self):
        """Daily 10:00 MSK summary of pending tasks for every active user."""
        logger.info("🔔 Daily task summary...")
        db = SessionLocal()
        try:
            user_repo = UserRepository(db)
            todo_repo = TodoItemRepository(db)
            users = user_repo.get_all_active()

            sent = 0
            for user in users:
                try:
                    pending = self._get_pending_tasks(todo_repo, user.id)
                    if pending:
                        await self._send_reminder(user, pending)
                        sent += 1
                except TelegramError as e:
                    logger.error(f"Daily summary to {user.id} failed: {e}")
                except Exception as e:
                    logger.error(f"Daily summary error for {user.id}: {e}")
            logger.info(f"Daily summary done | sent {sent}/{len(users)}")
        except Exception as e:
            logger.error(f"Critical error in daily summary: {e}", exc_info=True)
        finally:
            db.close()

    def _get_pending_tasks(self, todo_repo: TodoItemRepository, user_id: int) -> List[TodoItem]:
        """Pending/in-progress tasks due today or overdue, plus tasks with no date."""
        now = datetime.now(MSK_TZ)
        today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)

        all_pending = []
        for status in (TodoStatusEnum.PENDING, TodoStatusEnum.IN_PROGRESS):
            all_pending.extend(todo_repo.get_user_items(user_id, status=status))

        relevant = []
        for task in all_pending:
            if task.due_date is None:
                relevant.append(task)
            else:
                task_due = task.due_date
                if task_due.tzinfo is None:
                    task_due = pytz.UTC.localize(task_due).astimezone(MSK_TZ)
                if task_due <= today_end:
                    relevant.append(task)
        return relevant

    async def _send_reminder(self, user: User, tasks: List[TodoItem]):
        """Format and send the daily summary for one user."""
        now = datetime.now(MSK_TZ)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)

        overdue, today, no_date = [], [], []
        for task in tasks:
            if task.due_date is None:
                no_date.append(task)
            else:
                task_due = task.due_date
                if task_due.tzinfo is None:
                    task_due = pytz.UTC.localize(task_due).astimezone(MSK_TZ)
                if task_due < today_start:
                    overdue.append(task)
                elif today_start <= task_due <= today_end:
                    today.append(task)

        parts = ["🔔 <b>Доброе утро! Напоминаю о ваших делах:</b>\n"]
        if overdue:
            parts.append("\n⏰ <b>Просроченные дела:</b>")
            for t in overdue[:5]:
                emoji = "🔄" if t.status == TodoStatusEnum.IN_PROGRESS else "⏳"
                parts.append(f"{emoji} {t.title} <i>({t.due_date.strftime('%d.%m.%Y')})</i>")
            if len(overdue) > 5:
                parts.append(f"<i>... и ещё {len(overdue) - 5} дел</i>")
        if today:
            parts.append("\n📅 <b>На сегодня:</b>")
            for t in today[:5]:
                emoji = "🔄" if t.status == TodoStatusEnum.IN_PROGRESS else "⏳"
                parts.append(f"{emoji} {t.title}")
            if len(today) > 5:
                parts.append(f"<i>... и ещё {len(today) - 5} дел</i>")
        if no_date:
            parts.append("\n📝 <b>Без даты:</b>")
            for t in no_date[:3]:
                emoji = "🔄" if t.status == TodoStatusEnum.IN_PROGRESS else "⏳"
                parts.append(f"{emoji} {t.title}")
            if len(no_date) > 3:
                parts.append(f"<i>... и ещё {len(no_date) - 3} дел</i>")
        parts.append("\n💪 <i>Отличного дня и продуктивной работы!</i>")

        await self.bot.send_message(chat_id=user.id, text="\n".join(parts), parse_mode='HTML')


# Global instance (initialized in main.py post_init)
task_scheduler: SchedulerService = None


def init_scheduler(bot: Bot):
    """Create and start the scheduler (reminder tick + daily summary)."""
    global task_scheduler
    task_scheduler = SchedulerService(bot)
    task_scheduler.start()
    logger.info("Scheduler initialized and started")
