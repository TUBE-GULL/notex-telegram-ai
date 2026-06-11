# Схема базы данных NoteX Bot

## Общая структура

База данных состоит из 7 основных таблиц для управления задачами, покупками и идеями пользователей.

---

## 📊 Таблицы

### 1. **Users** - Пользователи
Хранит информацию о пользователях Telegram

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BigInteger (PK) | Telegram user ID |
| `username` | String(255) | Username в Telegram |
| `first_name` | String(255) | Имя пользователя |
| `last_name` | String(255) | Фамилия |
| `phone_number` | String(20) | Телефон |
| `language_code` | String(10) | Код языка (ru, en) |
| `is_premium` | Boolean | Премиум пользователь |
| `is_active` | Boolean | Активен ли аккаунт |
| `created_at` | DateTime | Дата создания |
| `updated_at` | DateTime | Дата обновления |

**Связи:**
- `todo_lists` → TodoList (one-to-many)
- `todo_items` → TodoItem (one-to-many)
- `wish_lists` → WishList (one-to-many)
- `purchases` → Purchase (one-to-many)
- `categories` → Category (one-to-many)
- `ideas` → Idea (one-to-many)

---

### 2. **TodoLists** - Списки задач
Группировка задач по спискам

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer (PK) | ID списка |
| `user_id` | BigInteger (FK) | Владелец списка |
| `title` | String(255) | Название списка |
| `description` | Text | Описание |
| `created_at` | DateTime | Дата создания |
| `updated_at` | DateTime | Дата обновления |

**Связи:**
- `user` → User (many-to-one)
- `items` → TodoItem (one-to-many)

---

### 3. **TodoItems** - Задачи (Дела)
Отдельные задачи с календарными датами

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer (PK) | ID задачи |
| `list_id` | Integer (FK) | Список задач (optional) |
| `user_id` | BigInteger (FK) | Владелец задачи |
| `title` | String(500) | Название задачи |
| `description` | Text | Подробное описание |
| `due_date` | DateTime | **Дата выполнения** 📅 |
| `priority` | Enum | Приоритет (low/medium/high) |
| `status` | Enum | Статус (pending/in_progress/completed/cancelled) |
| `completed_at` | DateTime | Дата завершения |
| `created_at` | DateTime | Дата создания |
| `updated_at` | DateTime | Дата обновления |

**Связи:**
- `user` → User (many-to-one)
- `todo_list` → TodoList (many-to-one)

**Индексы:**
- `user_id` - для быстрого поиска задач пользователя
- `due_date` - для поиска задач по датам
- `status` - для фильтрации по статусу

---

### 4. **WishLists** - Список желаний (Покупки)
Товары, которые пользователь хочет купить

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer (PK) | ID желания |
| `user_id` | BigInteger (FK) | Владелец |
| `title` | String(500) | Название товара |
| `description` | Text | Описание |
| `price` | Numeric(10,2) | Примерная цена |
| `currency` | String(3) | Валюта (RUB/USD/EUR) |
| `priority` | Enum | Приоритет |
| `url` | Text | Ссылка на товар |
| `image_url` | Text | Изображение товара |
| `is_purchased` | Boolean | Куплен ли товар |
| `purchased_at` | DateTime | Дата покупки |
| `created_at` | DateTime | Дата создания |
| `updated_at` | DateTime | Дата обновления |

**Связи:**
- `user` → User (many-to-one)
- `purchases` → Purchase (one-to-many)

**Индексы:**
- `user_id`
- `is_purchased`

---

### 5. **Categories** - Категории покупок
Категории для организации покупок

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer (PK) | ID категории |
| `user_id` | BigInteger (FK) | Владелец (NULL для системных) |
| `name` | String(100) | Название категории |
| `icon` | String(10) | Эмодзи иконка |
| `is_default` | Boolean | Системная категория |
| `created_at` | DateTime | Дата создания |

**Связи:**
- `user` → User (many-to-one)
- `purchases` → Purchase (one-to-many)

---

### 6. **Purchases** - Фактические покупки
История совершённых покупок

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer (PK) | ID покупки |
| `user_id` | BigInteger (FK) | Покупатель |
| `wish_item_id` | Integer (FK) | Связь с желанием (optional) |
| `category_id` | Integer (FK) | Категория (optional) |
| `title` | String(500) | Название покупки |
| `amount` | Numeric(10,2) | Сумма покупки |
| `currency` | String(3) | Валюта |
| `description` | Text | Описание |
| `receipt_photo` | Text | Telegram file_id чека |
| `purchase_date` | DateTime | **Дата покупки** 📅 |
| `created_at` | DateTime | Дата создания |
| `updated_at` | DateTime | Дата обновления |

**Связи:**
- `user` → User (many-to-one)
- `wish_item` → WishList (many-to-one)
- `category` → Category (many-to-one)

**Индексы:**
- `user_id`
- `purchase_date`

---

### 7. **Ideas** - Идеи
Заметки и идеи пользователя

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | Integer (PK) | ID идеи |
| `user_id` | BigInteger (FK) | Владелец |
| `title` | String(500) | Название идеи |
| `description` | Text | Подробное описание |
| `tags` | String(500) | Теги (через запятую) |
| `priority` | Enum | Приоритет |
| `is_archived` | Boolean | В архиве |
| `archived_at` | DateTime | Дата архивации |
| `created_at` | DateTime | Дата создания |
| `updated_at` | DateTime | Дата обновления |

**Связи:**
- `user` → User (many-to-one)

**Индексы:**
- `user_id`
- `is_archived`

---

## 🎯 Основные функции бота

### 1. Управление делами (TodoItems)

**Примеры запросов:**
```
Пользователь: "Добавь дела на субботу - записать песню"
Бот: Создаёт TodoItem с due_date на субботу

Пользователь: "Покажи дела на неделю"
Бот: SELECT * FROM todo_items WHERE user_id = ? AND due_date BETWEEN ? AND ?

Пользователь: "Удали дела на субботу - записать песню"
Бот: DELETE FROM todo_items WHERE user_id = ? AND title LIKE '%записать песню%' AND due_date = ?

Пользователь: "Измени дела на субботу - вместо песни записать стих"
Бот: UPDATE todo_items SET title = 'записать стих' WHERE ...
```

### 2. Управление покупками (WishList)

**Примеры запросов:**
```
Пользователь: "Добавь в покупки молоко и хлеб"
Бот: Создаёт 2 записи в wish_lists

Пользователь: "Покажи список покупок"
Бот: SELECT * FROM wish_lists WHERE user_id = ? AND is_purchased = FALSE

Пользователь: "Удали из покупок молоко"
Бот: DELETE FROM wish_lists WHERE title LIKE '%молоко%'
```

### 3. Управление идеями (Ideas)

**Примеры запросов:**
```
Пользователь: "Добавь идею - создать бота для заметок"
Бот: INSERT INTO ideas (title, ...)

Пользователь: "Покажи все идеи"
Бот: SELECT * FROM ideas WHERE user_id = ? AND is_archived = FALSE

Пользователь: "Архивируй идею про бота"
Бот: UPDATE ideas SET is_archived = TRUE, archived_at = NOW()
```

---

## 🔧 Важные особенности

### Календарь на 7 дней
LLM будет получать в контексте:
```python
# Текущая дата: 2025-11-20 (среда)
# Календарь на неделю:
# - Среда, 20 ноября (сегодня)
# - Четверг, 21 ноября
# - Пятница, 22 ноября
# - Суббота, 23 ноября
# - Воскресенье, 24 ноября
# - Понедельник, 25 ноября
# - Вторник, 26 ноября
```

### Индексы для быстрого поиска
- `user_id` - на всех таблицах
- `due_date` - для TodoItems (поиск по датам)
- `purchase_date` - для Purchases
- `status` - для TodoItems (фильтрация активных задач)
- `is_purchased` - для WishList
- `is_archived` - для Ideas

---

## 📝 Enum типы

### PriorityEnum
- `LOW` - низкий приоритет
- `MEDIUM` - средний приоритет (по умолчанию)
- `HIGH` - высокий приоритет

### TodoStatusEnum
- `PENDING` - ожидает выполнения
- `IN_PROGRESS` - в процессе
- `COMPLETED` - завершено
- `CANCELLED` - отменено

---

## 🔗 Связи между таблицами

```
User (1) ←→ (N) TodoList
User (1) ←→ (N) TodoItem
User (1) ←→ (N) WishList
User (1) ←→ (N) Purchase
User (1) ←→ (N) Category
User (1) ←→ (N) Idea

TodoList (1) ←→ (N) TodoItem
WishList (1) ←→ (N) Purchase
Category (1) ←→ (N) Purchase
```

---

## 💡 Преимущества структуры

1. **Гибкость** - дела могут быть в списках или отдельно
2. **Календарь** - `due_date` для задач, `purchase_date` для покупок
3. **Приоритеты** - для всех важных сущностей
4. **История** - покупки хранят историю с датами
5. **Архивация** - идеи можно архивировать, а не удалять
6. **Связи** - покупки связаны с желаниями и категориями
7. **Масштабируемость** - индексы для быстрого поиска

---

## 🚀 Следующие шаги

1. Создать миграции для новой таблицы `ideas`
2. Добавить repositories для работы с Ideas
3. Реализовать Function Calling для LLM
4. Добавить функции календаря в контекст LLM
5. Создать handlers для обработки команд
