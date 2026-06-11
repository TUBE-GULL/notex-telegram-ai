"""Date/time helpers shared by the agent prompt and tools. All times are MSK."""
from datetime import datetime, timedelta
from typing import Any, Dict

import pytz

MSK_TZ = pytz.timezone('Europe/Moscow')

WEEKDAYS_RU = [
    "Понедельник", "Вторник", "Среда",
    "Четверг", "Пятница", "Суббота", "Воскресенье",
]

_WEEKDAY_LOOKUP = {
    "понедельник": 0, "monday": 0,
    "вторник": 1, "tuesday": 1,
    "среда": 2, "wednesday": 2,
    "четверг": 3, "thursday": 3,
    "пятница": 4, "friday": 4,
    "суббота": 5, "saturday": 5,
    "воскресенье": 6, "sunday": 6,
}


def now_msk() -> datetime:
    """Current wall-clock time in MSK (naive)."""
    return datetime.now(MSK_TZ).replace(tzinfo=None)


def parse_relative_date(date_str: str) -> datetime:
    """Parse relative dates (сегодня, завтра, понедельник, ISO date, ...)."""
    date_str = (date_str or "").lower().strip()
    today = now_msk().replace(hour=0, minute=0, second=0, microsecond=0)

    if date_str in ("сегодня", "today"):
        return today
    if date_str in ("завтра", "tomorrow"):
        return today + timedelta(days=1)
    if date_str in ("послезавтра",):
        return today + timedelta(days=2)

    for day_name, day_num in _WEEKDAY_LOOKUP.items():
        if day_name in date_str:
            days_ahead = day_num - today.weekday()
            if days_ahead <= 0:  # day already passed this week -> next week
                days_ahead += 7
            return today + timedelta(days=days_ahead)

    try:
        return datetime.fromisoformat(date_str)
    except ValueError:
        return today


def get_week_calendar() -> Dict[str, Any]:
    """Generate a 7-day calendar starting today (MSK)."""
    today = now_msk()
    calendar = {
        "current_date": today.strftime("%Y-%m-%d"),
        "current_weekday": WEEKDAYS_RU[today.weekday()],
        "days": [],
    }
    for i in range(7):
        day = today + timedelta(days=i)
        calendar["days"].append({
            "date": day.strftime("%Y-%m-%d"),
            "weekday": WEEKDAYS_RU[day.weekday()],
            "is_today": i == 0,
            "day_name": "Сегодня" if i == 0 else ("Завтра" if i == 1 else WEEKDAYS_RU[day.weekday()]),
        })
    return calendar


def now_msk_text() -> str:
    """Current MSK date+time line for the system prompt (used for reminders)."""
    n = now_msk()
    return f"Текущее время: {n.strftime('%Y-%m-%d %H:%M')} ({WEEKDAYS_RU[n.weekday()]}), МСК"


def calendar_text() -> str:
    """Human-readable calendar block for the system prompt."""
    cal = get_week_calendar()
    lines = [now_msk_text(), "Календарь на неделю:"]
    for day in cal["days"]:
        lines.append(f"  - {day['day_name']}: {day['date']} ({day['weekday']})")
    return "\n".join(lines)
