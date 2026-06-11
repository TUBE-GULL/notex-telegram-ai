"""Service layer for database operations - high-level business logic."""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from database.repositories import (
    UserRepository,
    TodoListRepository,
    TodoItemRepository,
    WishListRepository,
    PurchaseRepository,
    CategoryRepository,
    IdeaRepository
)
from database.models import (
    User, TodoList, TodoItem, WishList, Purchase, Category, Idea,
    PriorityEnum, TodoStatusEnum
)

logger = logging.getLogger("NoteX.Services")


class DatabaseService:
    """Main database service providing high-level operations."""

    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.todo_lists = TodoListRepository(db)
        self.todo_items = TodoItemRepository(db)
        self.wishes = WishListRepository(db)
        self.purchases = PurchaseRepository(db)
        self.categories = CategoryRepository(db)
        self.ideas = IdeaRepository(db)

    # ============ USER OPERATIONS ============

    def register_user(
        self,
        user_id: int,
        first_name: str,
        last_name: Optional[str] = None,
        username: Optional[str] = None,
        language_code: str = "ru",
        is_premium: bool = False
    ) -> User:
        """Register or update user from Telegram."""
        return self.users.get_or_create(
            user_id=user_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
            language_code=language_code,
            is_premium=is_premium
        )

    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.users.get_by_id(user_id)

    def update_user_phone(self, user_id: int, phone_number: str) -> Optional[User]:
        """Update user phone number."""
        return self.users.update(user_id, phone_number=phone_number)

    # ============ TODO OPERATIONS ============

    def create_todo(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        due_date: Optional[datetime] = None,
        priority: str = "medium"
    ) -> TodoItem:
        """Create a new todo item."""
        priority_enum = PriorityEnum[priority.upper()]
        return self.todo_items.create(
            user_id=user_id,
            title=title,
            description=description,
            due_date=due_date,
            priority=priority_enum
        )

    def get_todos_for_today(self, user_id: int) -> List[TodoItem]:
        """Get todos for today."""
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        return self.todo_items.get_items_by_date(user_id, today)

    def get_active_todos(self, user_id: int) -> List[TodoItem]:
        """Get all active (pending/in_progress) todos."""
        return self.todo_items.get_user_items(
            user_id,
            status=TodoStatusEnum.PENDING
        ) + self.todo_items.get_user_items(
            user_id,
            status=TodoStatusEnum.IN_PROGRESS
        )

    def complete_todo(self, item_id: int) -> Optional[TodoItem]:
        """Mark todo as completed."""
        return self.todo_items.complete(item_id)

    def delete_todo(self, item_id: int) -> bool:
        """Delete todo item."""
        return self.todo_items.delete(item_id)

    def get_todos_summary(self, user_id: int) -> Dict[str, Any]:
        """Get summary of todos by status."""
        all_items = self.todo_items.get_user_items(user_id)

        summary = {
            "total": len(all_items),
            "pending": sum(1 for item in all_items if item.status == TodoStatusEnum.PENDING),
            "in_progress": sum(1 for item in all_items if item.status == TodoStatusEnum.IN_PROGRESS),
            "completed": sum(1 for item in all_items if item.status == TodoStatusEnum.COMPLETED),
        }
        return summary

    # ============ WISHLIST OPERATIONS ============

    def add_wish(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        price: Optional[float] = None,
        url: Optional[str] = None,
        priority: str = "medium"
    ) -> WishList:
        """Add item to wishlist."""
        priority_enum = PriorityEnum[priority.upper()]
        return self.wishes.create(
            user_id=user_id,
            title=title,
            description=description,
            price=price,
            url=url,
            priority=priority_enum
        )

    def get_active_wishes(self, user_id: int) -> List[WishList]:
        """Get all unpurchased wishes."""
        return self.wishes.get_user_wishes(user_id, is_purchased=False)

    def get_purchased_wishes(self, user_id: int) -> List[WishList]:
        """Get all purchased wishes."""
        return self.wishes.get_user_wishes(user_id, is_purchased=True)

    def buy_wish(self, wish_id: int, create_purchase: bool = True) -> Optional[WishList]:
        """Mark wish as purchased and optionally create purchase record."""
        wish = self.wishes.mark_as_purchased(wish_id)

        if wish and create_purchase:
            # Автоматически создаем запись о покупке
            self.purchases.create(
                user_id=wish.user_id,
                title=wish.title,
                amount=float(wish.price) if wish.price else 0.0,
                currency=wish.currency,
                purchase_date=datetime.now(),
                description=wish.description,
                wish_item_id=wish.id
            )

        return wish

    def delete_wish(self, wish_id: int) -> bool:
        """Delete wish item."""
        return self.wishes.delete(wish_id)

    # ============ PURCHASE OPERATIONS ============

    def add_purchase(
        self,
        user_id: int,
        title: str,
        amount: float,
        category_name: Optional[str] = None,
        purchase_date: Optional[datetime] = None,
        description: Optional[str] = None,
        receipt_photo: Optional[str] = None
    ) -> Purchase:
        """Add a new purchase."""
        # Find category by name if provided
        category_id = None
        if category_name:
            categories = self.categories.get_all_for_user(user_id)
            category = next((c for c in categories if c.name.lower() == category_name.lower()), None)
            if category:
                category_id = category.id

        if not purchase_date:
            purchase_date = datetime.now()

        return self.purchases.create(
            user_id=user_id,
            title=title,
            amount=amount,
            purchase_date=purchase_date,
            description=description,
            category_id=category_id,
            receipt_photo=receipt_photo
        )

    def get_purchases_for_month(self, user_id: int, year: int, month: int) -> List[Purchase]:
        """Get purchases for specific month."""
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)

        return self.purchases.get_user_purchases(
            user_id,
            start_date=start_date,
            end_date=end_date
        )

    def get_spending_summary(
        self,
        user_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get spending summary for period."""
        if not start_date:
            start_date = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if not end_date:
            end_date = datetime.now()

        purchases = self.purchases.get_user_purchases(
            user_id,
            start_date=start_date,
            end_date=end_date
        )

        total = sum(float(p.amount) for p in purchases)

        # Group by category
        by_category = {}
        for purchase in purchases:
            cat_name = purchase.category.name if purchase.category else "Без категории"
            if cat_name not in by_category:
                by_category[cat_name] = {
                    "count": 0,
                    "total": 0.0,
                    "icon": purchase.category.icon if purchase.category else "📦"
                }
            by_category[cat_name]["count"] += 1
            by_category[cat_name]["total"] += float(purchase.amount)

        return {
            "period_start": start_date,
            "period_end": end_date,
            "total_amount": total,
            "total_count": len(purchases),
            "by_category": by_category
        }

    def delete_purchase(self, purchase_id: int) -> bool:
        """Delete purchase."""
        return self.purchases.delete(purchase_id)

    # ============ CATEGORY OPERATIONS ============

    def get_categories(self, user_id: int) -> List[Category]:
        """Get all available categories for user."""
        return self.categories.get_all_for_user(user_id)

    def create_category(
        self,
        user_id: int,
        name: str,
        icon: Optional[str] = None
    ) -> Category:
        """Create custom category for user."""
        return self.categories.create(name=name, icon=icon, user_id=user_id)

    def delete_category(self, category_id: int) -> bool:
        """Delete custom category."""
        return self.categories.delete(category_id)

    # ============ IDEAS OPERATIONS ============

    def add_idea(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        tags: Optional[str] = None,
        priority: str = "medium"
    ) -> Idea:
        """Add a new idea."""
        priority_enum = PriorityEnum[priority.upper()]
        return self.ideas.create(
            user_id=user_id,
            title=title,
            description=description,
            tags=tags,
            priority=priority_enum
        )

    def get_active_ideas(self, user_id: int, tags: Optional[str] = None) -> List[Idea]:
        """Get all active (not archived) ideas."""
        return self.ideas.get_user_ideas(user_id, is_archived=False, tags=tags)

    def get_archived_ideas(self, user_id: int) -> List[Idea]:
        """Get all archived ideas."""
        return self.ideas.get_user_ideas(user_id, is_archived=True)

    def search_ideas(self, user_id: int, search_query: str) -> List[Idea]:
        """Search ideas by title."""
        return self.ideas.search_by_title(user_id, search_query)

    def update_idea(self, idea_id: int, **kwargs) -> Optional[Idea]:
        """Update idea."""
        return self.ideas.update(idea_id, **kwargs)

    def archive_idea(self, idea_id: int) -> Optional[Idea]:
        """Archive idea."""
        return self.ideas.archive(idea_id)

    def unarchive_idea(self, idea_id: int) -> Optional[Idea]:
        """Unarchive idea."""
        return self.ideas.unarchive(idea_id)

    def delete_idea(self, idea_id: int) -> bool:
        """Delete idea permanently."""
        return self.ideas.delete(idea_id)

    # ============ STATISTICS ============

    def get_user_statistics(self, user_id: int) -> Dict[str, Any]:
        """Get comprehensive user statistics."""
        todos_summary = self.get_todos_summary(user_id)
        active_wishes = len(self.get_active_wishes(user_id))
        active_ideas = len(self.get_active_ideas(user_id))

        # Current month spending
        current_month_spending = self.get_spending_summary(user_id)

        return {
            "todos": todos_summary,
            "active_wishes": active_wishes,
            "active_ideas": active_ideas,
            "current_month": {
                "total_spent": current_month_spending["total_amount"],
                "purchases_count": current_month_spending["total_count"]
            }
        }


# ============ Helper function ============

def get_db_service(db: Session) -> DatabaseService:
    """Factory function to get DatabaseService instance."""
    return DatabaseService(db)
