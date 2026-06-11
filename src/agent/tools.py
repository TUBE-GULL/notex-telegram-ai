"""Agent tools — LangChain @tool functions backed by the database layer.

Each tool receives the injected RunnableConfig (hidden from the LLM) to read
the current ``user_id`` and opens a short-lived DB session. The repository /
service layer is reused unchanged.
"""
import json
import logging
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Iterator, Tuple

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from database.base import SessionLocal
from database.services import DatabaseService
from agent.dates import parse_relative_date, get_week_calendar

logger = logging.getLogger("NoteX.Tools")


@contextmanager
def _session(config: RunnableConfig) -> Iterator[Tuple[DatabaseService, int]]:
    """Yield a (DatabaseService, user_id) pair bound to a fresh DB session."""
    user_id = config["configurable"]["user_id"]
    db = SessionLocal()
    try:
        yield DatabaseService(db), user_id
    finally:
        db.close()


def _dump(payload) -> str:
    """Serialize a tool result for the LLM."""
    return json.dumps(payload, ensure_ascii=False, default=str)


# ============ TODO ============

@tool
def create_todo(
    title: str,
    due_date: str = "",
    description: str = "",
    priority: str = "medium",
    config: RunnableConfig = None,
) -> str:
    """Создать новую задачу/дело. due_date — относительная ('суббота', 'завтра')
    или ISO-дата (YYYY-MM-DD). priority: low/medium/high."""
    with _session(config) as (svc, user_id):
        parsed = parse_relative_date(due_date) if due_date else None
        todo = svc.create_todo(
            user_id=user_id, title=title,
            description=description or None, due_date=parsed, priority=priority,
        )
        return _dump({
            "success": True,
            "message": f"Задача '{title}' создана",
            "id": todo.id,
            "due_date": todo.due_date.strftime("%Y-%m-%d") if todo.due_date else None,
        })


@tool
def get_todos(date: str = "", period: str = "all", config: RunnableConfig = None) -> str:
    """Получить дела. date — конкретная/относительная дата;
    period: today | week | all (активные)."""
    with _session(config) as (svc, user_id):
        if date:
            todos = svc.todo_items.get_items_by_date(user_id, parse_relative_date(date))
        elif period == "today":
            todos = svc.get_todos_for_today(user_id)
        elif period == "week":
            today = datetime.now()
            todos = []
            for i in range(7):
                todos.extend(svc.todo_items.get_items_by_date(user_id, today + timedelta(days=i)))
        else:
            todos = svc.get_active_todos(user_id)

        return _dump({
            "success": True,
            "count": len(todos),
            "data": [
                {
                    "id": t.id, "title": t.title, "description": t.description,
                    "due_date": t.due_date.strftime("%Y-%m-%d") if t.due_date else None,
                    "priority": t.priority.value, "status": t.status.value,
                }
                for t in todos
            ],
        })


@tool
def update_todo(
    search_query: str,
    new_title: str = "",
    new_description: str = "",
    new_due_date: str = "",
    new_priority: str = "",
    config: RunnableConfig = None,
) -> str:
    """Изменить задачу, найденную по search_query (части названия).
    Передавай только те поля, которые нужно изменить."""
    with _session(config) as (svc, user_id):
        todos = svc.todo_items.search_by_title(user_id, search_query)
        if not todos:
            return _dump({"success": False, "message": f"Задача '{search_query}' не найдена"})
        todo = todos[0]

        updates = {}
        if new_title:
            updates["title"] = new_title
        if new_description:
            updates["description"] = new_description
        if new_due_date:
            updates["due_date"] = parse_relative_date(new_due_date)
        if new_priority:
            from database.models import PriorityEnum
            updates["priority"] = PriorityEnum[new_priority.upper()]

        updated = svc.todo_items.update(todo.id, **updates)
        return _dump({"success": True, "message": f"Задача '{updated.title}' обновлена"})


@tool
def delete_todo(search_query: str, config: RunnableConfig = None) -> str:
    """Удалить задачу, найденную по search_query."""
    with _session(config) as (svc, user_id):
        todos = svc.todo_items.search_by_title(user_id, search_query)
        if not todos:
            return _dump({"success": False, "message": f"Задача '{search_query}' не найдена"})
        title = todos[0].title
        svc.delete_todo(todos[0].id)
        return _dump({"success": True, "message": f"Задача '{title}' удалена"})


@tool
def complete_todo(search_query: str, config: RunnableConfig = None) -> str:
    """Отметить задачу как выполненную (поиск по search_query)."""
    with _session(config) as (svc, user_id):
        todos = svc.todo_items.search_by_title(user_id, search_query)
        if not todos:
            return _dump({"success": False, "message": f"Задача '{search_query}' не найдена"})
        title = todos[0].title
        svc.complete_todo(todos[0].id)
        return _dump({"success": True, "message": f"Задача '{title}' выполнена"})


# ============ SHOPPING LIST ============

@tool
def add_to_shopping_list(items: list, config: RunnableConfig = None) -> str:
    """Добавить товары в список покупок. items — список объектов
    {title, description?, price?, priority?}. Можно добавлять несколько сразу."""
    with _session(config) as (svc, user_id):
        added = []
        for item in items:
            wish = svc.add_wish(
                user_id=user_id, title=item["title"],
                description=item.get("description"), price=item.get("price"),
                priority=item.get("priority", "medium"),
            )
            added.append(wish.title)
        return _dump({"success": True, "message": f"Добавлено товаров: {len(added)}", "data": added})


@tool
def get_shopping_list(show_purchased: bool = False, config: RunnableConfig = None) -> str:
    """Получить список покупок. show_purchased=True — показать купленные."""
    with _session(config) as (svc, user_id):
        wishes = svc.get_purchased_wishes(user_id) if show_purchased else svc.get_active_wishes(user_id)
        return _dump({
            "success": True,
            "count": len(wishes),
            "data": [
                {
                    "id": w.id, "title": w.title, "description": w.description,
                    "price": float(w.price) if w.price else None,
                    "priority": w.priority.value, "is_purchased": w.is_purchased,
                }
                for w in wishes
            ],
        })


@tool
def remove_from_shopping_list(search_query: str, config: RunnableConfig = None) -> str:
    """Удалить товар из списка покупок (поиск по названию)."""
    with _session(config) as (svc, user_id):
        wishes = svc.wishes.search_by_title(user_id, search_query)
        if not wishes:
            return _dump({"success": False, "message": f"Товар '{search_query}' не найден"})
        title = wishes[0].title
        svc.delete_wish(wishes[0].id)
        return _dump({"success": True, "message": f"Товар '{title}' удалён из списка"})


@tool
def mark_as_purchased(search_query: str, config: RunnableConfig = None) -> str:
    """Отметить товар как купленный (поиск по названию)."""
    with _session(config) as (svc, user_id):
        wishes = svc.wishes.search_by_title(user_id, search_query)
        if not wishes:
            return _dump({"success": False, "message": f"Товар '{search_query}' не найден"})
        title = wishes[0].title
        svc.buy_wish(wishes[0].id, create_purchase=True)
        return _dump({"success": True, "message": f"Товар '{title}' отмечен как купленный"})


# ============ IDEAS ============

@tool
def add_idea(
    title: str,
    description: str = "",
    tags: str = "",
    priority: str = "medium",
    config: RunnableConfig = None,
) -> str:
    """Сохранить новую идею/заметку. tags — через запятую."""
    with _session(config) as (svc, user_id):
        idea = svc.add_idea(
            user_id=user_id, title=title,
            description=description or None, tags=tags or None, priority=priority,
        )
        return _dump({"success": True, "message": f"Идея '{title}' добавлена", "id": idea.id})


@tool
def get_ideas(show_archived: bool = False, tags: str = "", config: RunnableConfig = None) -> str:
    """Получить идеи. show_archived=True — архивные; tags — фильтр по тегам."""
    with _session(config) as (svc, user_id):
        if show_archived:
            ideas = svc.get_archived_ideas(user_id)
        else:
            ideas = svc.get_active_ideas(user_id, tags=tags or None)
        return _dump({
            "success": True,
            "count": len(ideas),
            "data": [
                {
                    "id": i.id, "title": i.title, "description": i.description,
                    "tags": i.tags, "priority": i.priority.value, "is_archived": i.is_archived,
                }
                for i in ideas
            ],
        })


@tool
def update_idea(
    search_query: str,
    new_title: str = "",
    new_description: str = "",
    new_tags: str = "",
    config: RunnableConfig = None,
) -> str:
    """Изменить идею, найденную по search_query."""
    with _session(config) as (svc, user_id):
        ideas = svc.search_ideas(user_id, search_query)
        if not ideas:
            return _dump({"success": False, "message": f"Идея '{search_query}' не найдена"})
        updates = {}
        if new_title:
            updates["title"] = new_title
        if new_description:
            updates["description"] = new_description
        if new_tags:
            updates["tags"] = new_tags
        svc.update_idea(ideas[0].id, **updates)
        return _dump({"success": True, "message": f"Идея '{ideas[0].title}' обновлена"})


@tool
def archive_idea(search_query: str, config: RunnableConfig = None) -> str:
    """Архивировать идею (поиск по search_query)."""
    with _session(config) as (svc, user_id):
        ideas = svc.search_ideas(user_id, search_query)
        if not ideas:
            return _dump({"success": False, "message": f"Идея '{search_query}' не найдена"})
        svc.archive_idea(ideas[0].id)
        return _dump({"success": True, "message": f"Идея '{ideas[0].title}' архивирована"})


@tool
def delete_idea(search_query: str, config: RunnableConfig = None) -> str:
    """Удалить идею полностью (поиск по search_query)."""
    with _session(config) as (svc, user_id):
        ideas = svc.search_ideas(user_id, search_query)
        if not ideas:
            return _dump({"success": False, "message": f"Идея '{search_query}' не найдена"})
        title = ideas[0].title
        svc.delete_idea(ideas[0].id)
        return _dump({"success": True, "message": f"Идея '{title}' удалена"})


# ============ UTILITY ============

@tool
def get_calendar(config: RunnableConfig = None) -> str:
    """Получить календарь на ближайшие 7 дней с текущей датой."""
    return _dump({"success": True, "data": get_week_calendar()})


@tool
def get_summary(config: RunnableConfig = None) -> str:
    """Сводка по всем данным пользователя: дела, покупки, идеи, траты за месяц."""
    with _session(config) as (svc, user_id):
        return _dump({"success": True, "data": svc.get_user_statistics(user_id)})


# All tools exposed to the agent.
TOOLS = [
    create_todo, get_todos, update_todo, delete_todo, complete_todo,
    add_to_shopping_list, get_shopping_list, remove_from_shopping_list, mark_as_purchased,
    add_idea, get_ideas, update_idea, archive_idea, delete_idea,
    get_calendar, get_summary,
]
