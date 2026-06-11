"""Agent tools for reminders. Tools only WRITE rows to the DB — a scheduler tick
polls the table and fires due reminders, so tools stay decoupled from the runtime.

All times are wall-clock MSK. The LLM computes absolute times from the current
time (given in the system prompt), so there is no fragile NL date parsing here.
"""
import logging
import uuid
from datetime import datetime, timedelta

from apscheduler.triggers.cron import CronTrigger
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from database.base import SessionLocal
from database.models import Reminder
from agent.dates import MSK_TZ, now_msk

logger = logging.getLogger("NoteX.ReminderTools")

_DOW = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}


def _human_lead(minutes: int) -> str:
    if minutes % 1440 == 0:
        return f"{minutes // 1440} дн"
    if minutes % 60 == 0:
        return f"{minutes // 60} ч"
    return f"{minutes} мин"


@tool
def set_reminder(
    title: str,
    fire_at: str,
    lead_minutes: list = None,
    config: RunnableConfig = None,
) -> str:
    """Поставить РАЗОВОЕ напоминание или событие с предупреждениями.
    fire_at — абсолютное время события в формате 'YYYY-MM-DD HH:MM' (МСК); вычисли сам
    из фразы пользователя и текущего времени.
    lead_minutes — за сколько минут до события предупреждать. Примеры:
      - "напомни в 18:00 X"            -> lead_minutes=[0]
      - событие без уточнения          -> lead_minutes=[15, 0]  (за 15 мин и в момент)
      - "созвон 16:00, за 15,5,1 мин"  -> lead_minutes=[15, 5, 1]
      - "за день до"                   -> lead_minutes=[1440]
    Просрочённые оффсеты автоматически пропускаются."""
    user_id = config["configurable"]["user_id"]
    try:
        event = datetime.strptime(fire_at.strip(), "%Y-%m-%d %H:%M")
    except (ValueError, AttributeError):
        return f"Не понял время '{fire_at}'. Нужен формат YYYY-MM-DD HH:MM."

    now = now_msk()
    leads = sorted(set(lead_minutes or [0]), reverse=True)
    group = str(uuid.uuid4())

    db = SessionLocal()
    try:
        created = []
        for lead in leads:
            fire = event - timedelta(minutes=int(lead))
            if fire <= now:
                continue  # offset already in the past
            db.add(Reminder(
                user_id=user_id, title=title, kind="once", status="active",
                next_fire_at=fire, event_at=event, lead_min=int(lead), group_id=group,
            ))
            created.append((lead, fire))
        if not created:
            return "Все указанные времена уже прошли — уточни, на когда поставить."
        db.commit()
    finally:
        db.close()

    when = event.strftime("%d.%m %H:%M")
    if leads == [0]:
        return f"✅ Напоминание на {when}: {title}"
    offs = ", ".join(_human_lead(l) for l, _ in created if l > 0) or "в момент"
    return f"✅ Напоминание о «{title}» (событие {when}); предупрежу за: {offs}"


@tool
def set_recurring_reminder(
    title: str,
    time: str,
    repeat: dict = None,
    config: RunnableConfig = None,
) -> str:
    """Поставить ПОВТОРЯЮЩЕЕСЯ напоминание / будильник.
    time — 'HH:MM' (МСК).
    repeat — расписание:
      {"freq": "daily"}                              — каждый день
      {"freq": "weekly", "days": ["mon","wed"]}      — по этим дням (выходные=['sat','sun'], будни=['mon','tue','wed','thu','fri'])
      {"freq": "yearly", "month": 6, "day": 20}      — ежегодно (например день рождения)
    Если repeat не задан — каждый день."""
    user_id = config["configurable"]["user_id"]
    try:
        hh, mm = (int(x) for x in time.strip().split(":"))
    except (ValueError, AttributeError):
        return f"Не понял время '{time}'. Нужен формат HH:MM."

    repeat = repeat or {"freq": "daily"}
    freq = repeat.get("freq", "daily")
    r_dow = r_day = r_month = None

    if freq == "weekly":
        days = [d for d in (repeat.get("days") or []) if d in _DOW]
        if not days:
            return "Для weekly укажи days, например ['mon','wed'] (выходные = sat,sun)."
        r_dow = ",".join(days)
    elif freq == "yearly":
        r_month, r_day = repeat.get("month"), repeat.get("day")
        if not (r_month and r_day):
            return "Для yearly укажи month и day (например month=6, day=20)."
    elif freq != "daily":
        return f"Неизвестная частота '{freq}'. Используй daily / weekly / yearly."

    trigger = CronTrigger(minute=mm, hour=hh, day_of_week=r_dow, day=r_day, month=r_month, timezone=MSK_TZ)
    nxt = trigger.get_next_fire_time(None, datetime.now(MSK_TZ))
    if not nxt:
        return "Не удалось вычислить расписание — проверь параметры."

    db = SessionLocal()
    try:
        db.add(Reminder(
            user_id=user_id, title=title, kind="recurring", status="active",
            next_fire_at=nxt.replace(tzinfo=None),
            r_minute=mm, r_hour=hh, r_dow=r_dow, r_day=r_day, r_month=r_month,
        ))
        db.commit()
    finally:
        db.close()

    if freq == "daily":
        sched = f"каждый день в {hh:02d}:{mm:02d}"
    elif freq == "weekly":
        sched = f"по {r_dow} в {hh:02d}:{mm:02d}"
    else:
        sched = f"ежегодно {r_day:02d}.{r_month:02d} в {hh:02d}:{mm:02d}"
    return f"✅ Повторяющееся: {title} ({sched})"


@tool
def get_reminders(config: RunnableConfig = None) -> str:
    """Показать активные напоминания пользователя (разовые и повторяющиеся)."""
    user_id = config["configurable"]["user_id"]
    db = SessionLocal()
    try:
        rows = (
            db.query(Reminder)
            .filter(Reminder.user_id == user_id, Reminder.status == "active")
            .order_by(Reminder.next_fire_at)
            .all()
        )
        if not rows:
            return "Активных напоминаний нет."

        lines, seen_groups = [], set()
        for r in rows:
            if r.kind == "recurring":
                if r.r_dow:
                    when = f"по {r.r_dow} в {r.r_hour:02d}:{r.r_minute:02d}"
                elif r.r_month:
                    when = f"ежегодно {r.r_day:02d}.{r.r_month:02d}"
                else:
                    when = f"каждый день в {r.r_hour:02d}:{r.r_minute:02d}"
                lines.append(f"🔁 {r.title} — {when}")
            else:
                if r.group_id and r.group_id in seen_groups:
                    continue
                if r.group_id:
                    seen_groups.add(r.group_id)
                base = r.event_at or r.next_fire_at
                lines.append(f"⏰ {r.title} — {base.strftime('%d.%m %H:%M')}")
        return "Напоминания:\n" + "\n".join(lines)
    finally:
        db.close()


@tool
def cancel_reminder(search_query: str, config: RunnableConfig = None) -> str:
    """Отменить напоминание по тексту. Для события отменяет все предупреждения сразу."""
    user_id = config["configurable"]["user_id"]
    db = SessionLocal()
    try:
        match = (
            db.query(Reminder)
            .filter(
                Reminder.user_id == user_id,
                Reminder.status == "active",
                Reminder.title.ilike(f"%{search_query}%"),
            )
            .order_by(Reminder.next_fire_at)
            .first()
        )
        if not match:
            return f"Напоминание '{search_query}' не найдено."

        q = db.query(Reminder).filter(Reminder.user_id == user_id, Reminder.status == "active")
        if match.group_id:
            q = q.filter(Reminder.group_id == match.group_id)
        else:
            q = q.filter(Reminder.id == match.id)
        q.update({Reminder.status: "cancelled"}, synchronize_session=False)
        db.commit()
        return f"✅ Отменил напоминание: {match.title}"
    finally:
        db.close()


REMINDER_TOOLS = [set_reminder, set_recurring_reminder, get_reminders, cancel_reminder]
