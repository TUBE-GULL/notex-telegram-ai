"""SQLAlchemy database models for NoteX application."""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, BigInteger, Boolean,
    DateTime, Text, Numeric, ForeignKey, Enum
)
from sqlalchemy.orm import relationship
import enum

from database.base import Base


class PriorityEnum(enum.Enum):
    """Priority levels for tasks and wishes."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TodoStatusEnum(enum.Enum):
    """Status for todo items."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class User(Base):
    """User model - stores Telegram user information."""
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, index=True)  # Telegram user ID
    username = Column(String(255), nullable=True, index=True)
    first_name = Column(String(255), nullable=False)
    last_name = Column(String(255), nullable=True)
    phone_number = Column(String(20), nullable=True)
    language_code = Column(String(10), default="ru")
    is_premium = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    todo_lists = relationship("TodoList", back_populates="user", cascade="all, delete-orphan")
    todo_items = relationship("TodoItem", back_populates="user", cascade="all, delete-orphan")
    wish_lists = relationship("WishList", back_populates="user", cascade="all, delete-orphan")
    purchases = relationship("Purchase", back_populates="user", cascade="all, delete-orphan")
    categories = relationship("Category", back_populates="user", cascade="all, delete-orphan")
    ideas = relationship("Idea", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, name={self.first_name})>"


class TodoList(Base):
    """Todo list model - groups of todo items."""
    __tablename__ = "todo_lists"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="todo_lists")
    items = relationship("TodoItem", back_populates="todo_list", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<TodoList(id={self.id}, title={self.title})>"


class TodoItem(Base):
    """Todo item model - individual tasks with calendar dates."""
    __tablename__ = "todo_items"

    id = Column(Integer, primary_key=True, index=True)
    list_id = Column(Integer, ForeignKey("todo_lists.id", ondelete="CASCADE"), nullable=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=True, index=True)  # Календарная дата
    priority = Column(Enum(PriorityEnum), default=PriorityEnum.MEDIUM)
    status = Column(Enum(TodoStatusEnum), default=TodoStatusEnum.PENDING, index=True)

    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="todo_items")
    todo_list = relationship("TodoList", back_populates="items")

    def __repr__(self):
        return f"<TodoItem(id={self.id}, title={self.title}, status={self.status})>"


class WishList(Base):
    """Wish list model - items user wants to buy (желания)."""
    __tablename__ = "wish_lists"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Numeric(10, 2), nullable=True)  # Примерная цена
    currency = Column(String(3), default="RUB")  # RUB, USD, EUR
    priority = Column(Enum(PriorityEnum), default=PriorityEnum.MEDIUM)
    url = Column(Text, nullable=True)  # Ссылка на товар
    image_url = Column(Text, nullable=True)  # Изображение товара

    is_purchased = Column(Boolean, default=False, index=True)
    purchased_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="wish_lists")
    purchases = relationship("Purchase", back_populates="wish_item")

    def __repr__(self):
        return f"<WishList(id={self.id}, title={self.title}, purchased={self.is_purchased})>"


class Category(Base):
    """Category model - categories for purchases."""
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)

    name = Column(String(100), nullable=False)
    icon = Column(String(10), nullable=True)  # Эмодзи
    is_default = Column(Boolean, default=False)  # Системная категория

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="categories")
    purchases = relationship("Purchase", back_populates="category")

    def __repr__(self):
        return f"<Category(id={self.id}, name={self.name})>"


class Purchase(Base):
    """Purchase model - actual purchases by date (фактические покупки)."""
    __tablename__ = "purchases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    wish_item_id = Column(Integer, ForeignKey("wish_lists.id", ondelete="SET NULL"), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)

    title = Column(String(500), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)  # Сумма покупки
    currency = Column(String(3), default="RUB")
    description = Column(Text, nullable=True)
    receipt_photo = Column(Text, nullable=True)  # Telegram file_id фото чека

    purchase_date = Column(DateTime, nullable=False, index=True)  # Дата покупки
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="purchases")
    wish_item = relationship("WishList", back_populates="purchases")
    category = relationship("Category", back_populates="purchases")

    def __repr__(self):
        return f"<Purchase(id={self.id}, title={self.title}, amount={self.amount})>"


class Idea(Base):
    """Idea model - user ideas and notes."""
    __tablename__ = "ideas"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    tags = Column(String(500), nullable=True)  # Теги через запятую
    priority = Column(Enum(PriorityEnum), default=PriorityEnum.MEDIUM)

    is_archived = Column(Boolean, default=False, index=True)
    archived_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="ideas")

    def __repr__(self):
        return f"<Idea(id={self.id}, title={self.title}, archived={self.is_archived})>"


class Reminder(Base):
    """Time-based reminder. Single source of truth — a scheduler tick polls this
    table every minute and fires anything due. Survives restarts automatically.

    Times are wall-clock MSK. One logical "event with warnings" is several `once`
    rows sharing a `group_id` (e.g. fire 15/5/1 min before). Recurring reminders
    (alarms, weekdays, birthdays) store cron-like fields and advance next_fire_at.
    """
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(500), nullable=False)                      # what to remind about
    kind = Column(String(20), default="once")                        # once | recurring
    status = Column(String(20), default="active", index=True)        # active | done | cancelled
    next_fire_at = Column(DateTime, nullable=False, index=True)       # when this row fires next (MSK)

    # once / lead-time:
    event_at = Column(DateTime, nullable=True)                       # base event time (for wording)
    lead_min = Column(Integer, nullable=True)                        # minutes before event this row fires
    group_id = Column(String(36), nullable=True, index=True)         # links a lead-time set

    # recurring (maps to APScheduler CronTrigger fields):
    r_minute = Column(Integer, nullable=True)
    r_hour = Column(Integer, nullable=True)
    r_dow = Column(String(40), nullable=True)                        # "mon,wed" or NULL = every day
    r_day = Column(Integer, nullable=True)                           # day of month (monthly/yearly)
    r_month = Column(Integer, nullable=True)                         # month (yearly / birthday)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Reminder(id={self.id}, kind={self.kind}, next_fire_at={self.next_fire_at}, status={self.status})>"


class UserMemory(Base):
    """Long-term memory profile — a single compact document per user.

    Maintained in the background by the memory agent (self-editing profile):
    the agent merges new information into ``profile`` and keeps it bounded.
    Injected into the main agent's system prompt every turn.
    """
    __tablename__ = "user_memory"

    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    profile = Column(Text, nullable=True)  # compact structured portrait of the user

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<UserMemory(user_id={self.user_id}, len={len(self.profile or '')})>"
