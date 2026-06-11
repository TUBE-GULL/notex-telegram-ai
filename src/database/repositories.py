"""Repository classes for database operations."""
import logging
from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from database.models import (
    User, TodoList, TodoItem, WishList, Purchase, Category, Idea,
    PriorityEnum, TodoStatusEnum
)

logger = logging.getLogger("NoteX.Repository")


class UserRepository:
    """Repository for User operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by Telegram ID."""
        return self.db.query(User).filter(User.id == user_id).first()

    def create(
        self,
        user_id: int,
        first_name: str,
        last_name: Optional[str] = None,
        username: Optional[str] = None,
        phone_number: Optional[str] = None,
        language_code: str = "ru",
        is_premium: bool = False
    ) -> User:
        """Create new user."""
        user = User(
            id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            language_code=language_code,
            is_premium=is_premium
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        logger.info(f"Created user: {user_id} ({username})")
        return user

    def get_or_create(
        self,
        user_id: int,
        first_name: str,
        **kwargs
    ) -> User:
        """Get existing user or create new one."""
        user = self.get_by_id(user_id)
        if user:
            # Update user info if changed
            user.first_name = first_name
            user.last_name = kwargs.get('last_name')
            user.username = kwargs.get('username')
            user.language_code = kwargs.get('language_code', 'ru')
            user.is_premium = kwargs.get('is_premium', False)
            user.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(user)
            return user
        return self.create(user_id, first_name, **kwargs)

    def update(self, user_id: int, **kwargs) -> Optional[User]:
        """Update user information."""
        user = self.get_by_id(user_id)
        if user:
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            user.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(user)
        return user

    def get_all_active(self) -> List[User]:
        """Get all active users."""
        return self.db.query(User).filter(User.is_active == True).all()


class TodoListRepository:
    """Repository for TodoList operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: int, title: str, description: Optional[str] = None) -> TodoList:
        """Create new todo list."""
        todo_list = TodoList(
            user_id=user_id,
            title=title,
            description=description
        )
        self.db.add(todo_list)
        self.db.commit()
        self.db.refresh(todo_list)
        logger.info(f"Created todo list: {todo_list.id} for user {user_id}")
        return todo_list

    def get_by_id(self, list_id: int) -> Optional[TodoList]:
        """Get todo list by ID."""
        return self.db.query(TodoList).filter(TodoList.id == list_id).first()

    def get_user_lists(self, user_id: int) -> List[TodoList]:
        """Get all todo lists for user."""
        return self.db.query(TodoList).filter(TodoList.user_id == user_id).all()

    def update(self, list_id: int, **kwargs) -> Optional[TodoList]:
        """Update todo list."""
        todo_list = self.get_by_id(list_id)
        if todo_list:
            for key, value in kwargs.items():
                if hasattr(todo_list, key):
                    setattr(todo_list, key, value)
            todo_list.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(todo_list)
        return todo_list

    def delete(self, list_id: int) -> bool:
        """Delete todo list."""
        todo_list = self.get_by_id(list_id)
        if todo_list:
            self.db.delete(todo_list)
            self.db.commit()
            return True
        return False


class TodoItemRepository:
    """Repository for TodoItem operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        list_id: Optional[int] = None,
        due_date: Optional[datetime] = None,
        priority: PriorityEnum = PriorityEnum.MEDIUM
    ) -> TodoItem:
        """Create new todo item."""
        todo_item = TodoItem(
            user_id=user_id,
            list_id=list_id,
            title=title,
            description=description,
            due_date=due_date,
            priority=priority
        )
        self.db.add(todo_item)
        self.db.commit()
        self.db.refresh(todo_item)
        logger.info(f"Created todo item: {todo_item.id} for user {user_id}")
        return todo_item

    def get_by_id(self, item_id: int) -> Optional[TodoItem]:
        """Get todo item by ID."""
        return self.db.query(TodoItem).filter(TodoItem.id == item_id).first()

    def get_user_items(
        self,
        user_id: int,
        status: Optional[TodoStatusEnum] = None,
        list_id: Optional[int] = None
    ) -> List[TodoItem]:
        """Get todo items for user with optional filters."""
        query = self.db.query(TodoItem).filter(TodoItem.user_id == user_id)

        if status:
            query = query.filter(TodoItem.status == status)
        if list_id:
            query = query.filter(TodoItem.list_id == list_id)

        return query.order_by(TodoItem.due_date.asc()).all()

    def get_items_by_date(self, user_id: int, date: datetime) -> List[TodoItem]:
        """Get todo items for specific date."""
        start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date.replace(hour=23, minute=59, second=59)

        return self.db.query(TodoItem).filter(
            and_(
                TodoItem.user_id == user_id,
                TodoItem.due_date >= start_date,
                TodoItem.due_date <= end_date
            )
        ).all()

    def search_by_title(self, user_id: int, search_query: str) -> List[TodoItem]:
        """Search todo items by title."""
        return self.db.query(TodoItem).filter(
            and_(
                TodoItem.user_id == user_id,
                TodoItem.title.ilike(f"%{search_query}%")
            )
        ).all()

    def update(self, item_id: int, **kwargs) -> Optional[TodoItem]:
        """Update todo item."""
        todo_item = self.get_by_id(item_id)
        if todo_item:
            for key, value in kwargs.items():
                if hasattr(todo_item, key):
                    setattr(todo_item, key, value)
            todo_item.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(todo_item)
        return todo_item

    def complete(self, item_id: int) -> Optional[TodoItem]:
        """Mark todo item as completed."""
        return self.update(
            item_id,
            status=TodoStatusEnum.COMPLETED,
            completed_at=datetime.utcnow()
        )

    def delete(self, item_id: int) -> bool:
        """Delete todo item."""
        todo_item = self.get_by_id(item_id)
        if todo_item:
            self.db.delete(todo_item)
            self.db.commit()
            return True
        return False


class WishListRepository:
    """Repository for WishList operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        price: Optional[float] = None,
        currency: str = "RUB",
        priority: PriorityEnum = PriorityEnum.MEDIUM,
        url: Optional[str] = None,
        image_url: Optional[str] = None
    ) -> WishList:
        """Create new wish item."""
        wish_item = WishList(
            user_id=user_id,
            title=title,
            description=description,
            price=price,
            currency=currency,
            priority=priority,
            url=url,
            image_url=image_url
        )
        self.db.add(wish_item)
        self.db.commit()
        self.db.refresh(wish_item)
        logger.info(f"Created wish item: {wish_item.id} for user {user_id}")
        return wish_item

    def get_by_id(self, wish_id: int) -> Optional[WishList]:
        """Get wish item by ID."""
        return self.db.query(WishList).filter(WishList.id == wish_id).first()

    def get_user_wishes(
        self,
        user_id: int,
        is_purchased: Optional[bool] = None
    ) -> List[WishList]:
        """Get wish items for user."""
        query = self.db.query(WishList).filter(WishList.user_id == user_id)

        if is_purchased is not None:
            query = query.filter(WishList.is_purchased == is_purchased)

        return query.order_by(desc(WishList.priority)).all()

    def search_by_title(self, user_id: int, search_query: str) -> List[WishList]:
        """Search wish items by title."""
        return self.db.query(WishList).filter(
            and_(
                WishList.user_id == user_id,
                WishList.title.ilike(f"%{search_query}%")
            )
        ).all()

    def mark_as_purchased(self, wish_id: int) -> Optional[WishList]:
        """Mark wish item as purchased."""
        wish_item = self.get_by_id(wish_id)
        if wish_item:
            wish_item.is_purchased = True
            wish_item.purchased_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(wish_item)
        return wish_item

    def update(self, wish_id: int, **kwargs) -> Optional[WishList]:
        """Update wish item."""
        wish_item = self.get_by_id(wish_id)
        if wish_item:
            for key, value in kwargs.items():
                if hasattr(wish_item, key):
                    setattr(wish_item, key, value)
            wish_item.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(wish_item)
        return wish_item

    def delete(self, wish_id: int) -> bool:
        """Delete wish item."""
        wish_item = self.get_by_id(wish_id)
        if wish_item:
            self.db.delete(wish_item)
            self.db.commit()
            return True
        return False


class PurchaseRepository:
    """Repository for Purchase operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        title: str,
        amount: float,
        purchase_date: datetime,
        currency: str = "RUB",
        description: Optional[str] = None,
        category_id: Optional[int] = None,
        wish_item_id: Optional[int] = None,
        receipt_photo: Optional[str] = None
    ) -> Purchase:
        """Create new purchase."""
        purchase = Purchase(
            user_id=user_id,
            title=title,
            amount=amount,
            currency=currency,
            purchase_date=purchase_date,
            description=description,
            category_id=category_id,
            wish_item_id=wish_item_id,
            receipt_photo=receipt_photo
        )
        self.db.add(purchase)
        self.db.commit()
        self.db.refresh(purchase)
        logger.info(f"Created purchase: {purchase.id} for user {user_id}")
        return purchase

    def get_by_id(self, purchase_id: int) -> Optional[Purchase]:
        """Get purchase by ID."""
        return self.db.query(Purchase).filter(Purchase.id == purchase_id).first()

    def get_user_purchases(
        self,
        user_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        category_id: Optional[int] = None
    ) -> List[Purchase]:
        """Get purchases for user with optional filters."""
        query = self.db.query(Purchase).filter(Purchase.user_id == user_id)

        if start_date:
            query = query.filter(Purchase.purchase_date >= start_date)
        if end_date:
            query = query.filter(Purchase.purchase_date <= end_date)
        if category_id:
            query = query.filter(Purchase.category_id == category_id)

        return query.order_by(desc(Purchase.purchase_date)).all()

    def get_total_by_period(
        self,
        user_id: int,
        start_date: datetime,
        end_date: datetime
    ) -> float:
        """Get total spending for period."""
        from sqlalchemy import func

        result = self.db.query(func.sum(Purchase.amount)).filter(
            and_(
                Purchase.user_id == user_id,
                Purchase.purchase_date >= start_date,
                Purchase.purchase_date <= end_date
            )
        ).scalar()

        return float(result) if result else 0.0

    def update(self, purchase_id: int, **kwargs) -> Optional[Purchase]:
        """Update purchase."""
        purchase = self.get_by_id(purchase_id)
        if purchase:
            for key, value in kwargs.items():
                if hasattr(purchase, key):
                    setattr(purchase, key, value)
            purchase.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(purchase)
        return purchase

    def delete(self, purchase_id: int) -> bool:
        """Delete purchase."""
        purchase = self.get_by_id(purchase_id)
        if purchase:
            self.db.delete(purchase)
            self.db.commit()
            return True
        return False


class CategoryRepository:
    """Repository for Category operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        name: str,
        icon: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> Category:
        """Create new category."""
        category = Category(
            name=name,
            icon=icon,
            user_id=user_id,
            is_default=user_id is None
        )
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        logger.info(f"Created category: {category.id} ({name})")
        return category

    def get_by_id(self, category_id: int) -> Optional[Category]:
        """Get category by ID."""
        return self.db.query(Category).filter(Category.id == category_id).first()

    def get_all_for_user(self, user_id: int) -> List[Category]:
        """Get all categories available for user (default + user's custom)."""
        return self.db.query(Category).filter(
            or_(
                Category.is_default == True,
                Category.user_id == user_id
            )
        ).all()

    def get_default_categories(self) -> List[Category]:
        """Get all default system categories."""
        return self.db.query(Category).filter(Category.is_default == True).all()

    def delete(self, category_id: int) -> bool:
        """Delete category (only custom categories)."""
        category = self.get_by_id(category_id)
        if category and not category.is_default:
            self.db.delete(category)
            self.db.commit()
            return True
        return False


class IdeaRepository:
    """Repository for Idea operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        tags: Optional[str] = None,
        priority: PriorityEnum = PriorityEnum.MEDIUM
    ) -> Idea:
        """Create new idea."""
        idea = Idea(
            user_id=user_id,
            title=title,
            description=description,
            tags=tags,
            priority=priority
        )
        self.db.add(idea)
        self.db.commit()
        self.db.refresh(idea)
        logger.info(f"Created idea: {idea.id} for user {user_id}")
        return idea

    def get_by_id(self, idea_id: int) -> Optional[Idea]:
        """Get idea by ID."""
        return self.db.query(Idea).filter(Idea.id == idea_id).first()

    def get_user_ideas(
        self,
        user_id: int,
        is_archived: bool = False,
        tags: Optional[str] = None
    ) -> List[Idea]:
        """Get ideas for user with optional filters."""
        query = self.db.query(Idea).filter(
            and_(
                Idea.user_id == user_id,
                Idea.is_archived == is_archived
            )
        )

        if tags:
            # Simple tag search (can be improved with proper tag system)
            query = query.filter(Idea.tags.contains(tags))

        return query.order_by(desc(Idea.created_at)).all()

    def search_by_title(self, user_id: int, search_query: str) -> List[Idea]:
        """Search ideas by title."""
        return self.db.query(Idea).filter(
            and_(
                Idea.user_id == user_id,
                Idea.title.ilike(f"%{search_query}%")
            )
        ).all()

    def update(self, idea_id: int, **kwargs) -> Optional[Idea]:
        """Update idea."""
        idea = self.get_by_id(idea_id)
        if idea:
            for key, value in kwargs.items():
                if hasattr(idea, key):
                    setattr(idea, key, value)
            idea.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(idea)
        return idea

    def archive(self, idea_id: int) -> Optional[Idea]:
        """Archive idea."""
        idea = self.get_by_id(idea_id)
        if idea:
            idea.is_archived = True
            idea.archived_at = datetime.utcnow()
            idea.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(idea)
            logger.info(f"Archived idea: {idea_id}")
        return idea

    def unarchive(self, idea_id: int) -> Optional[Idea]:
        """Unarchive idea."""
        idea = self.get_by_id(idea_id)
        if idea:
            idea.is_archived = False
            idea.archived_at = None
            idea.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(idea)
            logger.info(f"Unarchived idea: {idea_id}")
        return idea

    def delete(self, idea_id: int) -> bool:
        """Delete idea permanently."""
        idea = self.get_by_id(idea_id)
        if idea:
            self.db.delete(idea)
            self.db.commit()
            return True
        return False
