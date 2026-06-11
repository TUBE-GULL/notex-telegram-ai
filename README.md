# NoteX — Telegram AI Assistant

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)](https://www.langchain.com/)
[![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE?logoColor=white)](https://www.deepseek.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?logoColor=white)](https://www.sqlalchemy.org/)
[![python-telegram-bot](https://img.shields.io/badge/python--telegram--bot-26A5E4?logo=telegram&logoColor=white)](https://python-telegram-bot.org/)
[![APScheduler](https://img.shields.io/badge/APScheduler-3776AB?logoColor=white)](https://apscheduler.readthedocs.io/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

AI-ассистент в Telegram для управления делами, покупками и идеями через естественный диалог.
Построен как **агент на LangGraph**: модель сама решает, какие действия выполнить, помнит контекст
разговора и ведёт долгосрочный портрет пользователя, а также умеет ставить напоминания.

> ⚠️ **Статус: MVP, в активной разработке.**
> Это не готовый продукт — функциональность развивается, структура и поведение могут меняться.
> Проект сделан в учебно-портфельных целях для отработки агентного стека (LangGraph + LLM).

---

## Возможности

- **Дела** — создание задач с датами, просмотр на день/неделю, изменение, удаление, отметка о выполнении.
- **Покупки** — список желаний, добавление нескольких товаров за раз, отметка о покупке.
- **Идеи** — заметки с тегами, архивация, удаление.
- **Напоминания** — разовые («через 2 часа»), события с предупреждениями («за 15, 5, 1 минуту»),
  повторяющиеся (каждый день / по дням недели / ежегодно — день рождения).
- **Краткосрочная память** — бот помнит последние сообщения разговора.
- **Долгосрочная память** — фоновый агент ведёт компактный профиль пользователя (предпочтения, привычки).
- **Голосовые сообщения** — распознавание речи (опционально, через OpenRouter).
- **Ежедневная сводка** — напоминание о незавершённых делах.

---

## Стек

- **Python 3.11**
- **LangGraph** — агентный цикл (ReAct), `create_react_agent`
- **LangChain** (`langchain-core`, `langchain-deepseek`) — инструменты и интеграция с LLM
- **DeepSeek** — основная LLM (`deepseek-chat`)
- **PostgreSQL** + **SQLAlchemy** — данные, память диалога (checkpointer), напоминания
- **python-telegram-bot** — интерфейс Telegram (polling)
- **APScheduler** — планировщик напоминаний и сводок
- **OpenRouter** — транскрипция голосовых (опционально)
- **Docker / Docker Compose** — запуск

---

## Архитектура

```
Telegram → handler → агент (LangGraph create_react_agent)
                          │
        ┌─────────────────┼──────────────────┐
        ▼                 ▼                   ▼
   ChatDeepSeek      инструменты (@tool)   память
   (рассуждение)     дела/покупки/идеи/    checkpointer (контекст)
                     напоминания           + профиль (фоновый агент)
```

- **Агентный цикл** — `create_react_agent`: модель в несколько шагов решает, какие инструменты вызвать.
- **Краткосрочная память** — `AsyncPostgresSaver` (PostgreSQL), в контекст подаётся окно последних сообщений.
- **Долгосрочная память** — отдельный фоновый агент после каждого ответа обновляет компактный профиль
  пользователя в таблице `user_memory` (без эмбеддингов), профиль подмешивается в системный промпт.
- **Напоминания** — единственный источник правды — таблица `reminders`; планировщик раз в минуту
  опрашивает БД и отправляет то, что наступило (переживает перезапуск).

---

## Установка и запуск

Нужен установленный Docker и Docker Compose.

```bash
git clone https://github.com/TUBE-GULL/notex-telegram-ai.git
cd notex-telegram-ai

# создать .env из шаблона и заполнить значения
cp .env.example .env
nano .env

docker compose up --build
```

Таблицы базы данных создаются автоматически при первом запуске.
Признак успешного старта в логах: `Agent ready` → `Starting bot polling`.

---

## Конфигурация (.env)

| Переменная | Обязательная | Описание |
|---|---|---|
| `TOKEN` | да | токен Telegram-бота (от @BotFather) |
| `API_KEY_DEEPSEEK` | да | API-ключ DeepSeek (LLM агента) |
| `API_KEY_OPENROUTER` | нет | ключ OpenRouter для распознавания голоса |
| `OPENROUTER_MODEL` / `OPENROUTER_AUDIO` | нет | модели OpenRouter (чат/аудио) |
| `DB_HOST` | да | хост Postgres (в Docker — `postgres`) |
| `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` | нет | параметры БД (есть значения по умолчанию) |

Шаблон со всеми переменными — в [`.env.example`](.env.example).

---

## Структура проекта

```
src/
├── main.py                  # точка входа: handlers, post_init, планировщик
├── agent/
│   ├── graph.py             # сборка ReAct-агента + run_agent
│   ├── model.py             # ChatDeepSeek
│   ├── tools.py             # инструменты: дела / покупки / идеи
│   ├── reminder_tools.py    # инструменты напоминаний
│   ├── memory_agent.py      # фоновый агент долгосрочной памяти (профиль)
│   ├── prompt.py            # сборка системного промпта (профиль + время + окно истории)
│   └── dates.py             # работа с датами/временем (МСК)
├── core/
│   ├── config.py            # настройки из .env
│   └── logger.py
├── database/
│   ├── base.py              # engine / session / init_db
│   ├── models.py            # SQLAlchemy-модели (дела, покупки, идеи, память, напоминания)
│   ├── repositories.py      # доступ к данным
│   └── services.py          # сервисный слой
├── llm/
│   ├── openrouter.py        # транскрипция голоса (опционально)
│   └── promt.py             # текст системного промпта
└── services/
    ├── chat.py              # текстовые сообщения
    ├── voice.py             # голосовые сообщения
    ├── scheduler.py         # планировщик напоминаний (polling) + ежедневная сводка
    ├── start.py / help.py / about.py / clear_history.py
```

---

## Подробное описание функционала

### Инструменты агента
Агенту доступно ~20 инструментов через декоратор `@tool` — модель выбирает их сама по тексту запроса:
дела (`create_todo`, `get_todos`, `update_todo`, `delete_todo`, `complete_todo`), покупки
(`add_to_shopping_list`, `get_shopping_list`, `mark_as_purchased`, …), идеи (`add_idea`, `get_ideas`,
`archive_idea`, …), напоминания (`set_reminder`, `set_recurring_reminder`, `get_reminders`,
`cancel_reminder`) и утилиты (`get_calendar`, `get_summary`).

### Напоминания
- **Разовое:** «напомни в 18:00 позвонить» / «через 2 часа».
- **Событие с предупреждениями:** «созвон в 16:00, за 15, 5 и 1 минуту» — несколько уведомлений
  по оффсетам до события (`событие − оффсет`).
- **Повторяющееся / будильник:** «каждый день в 8:00», «по будням в 9:00», «по выходным»,
  «день рождения 20 июня» (ежегодно).

Абсолютное время вычисляет сама модель (текущее время МСК передаётся в промпт), поэтому нет хрупкого
парсинга формулировок. Все времена — МСК.

### Память
- **Контекст разговора** хранится в PostgreSQL (LangGraph checkpointer), в модель подаётся окно
  последних сообщений.
- **Профиль пользователя** обновляется фоновым агентом после каждого ответа: новые устойчивые факты
  сливаются в компактный документ, который учитывается в последующих диалогах.

---

## Планы развития

- Распознавание чеков по фото (Vision) и автоматический учёт покупок.
- Inline-кнопки и подтверждения действий.
- Аналитика трат и отчёты.
- Долгосрочная память с семантическим поиском (pgvector).

---

## Лицензия

[MIT](LICENSE)
