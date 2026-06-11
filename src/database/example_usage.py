"""Example usage of database services.

This file demonstrates how to use the database layer in your Telegram bot.
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_db, get_db_service
from core.logger import setup_logger


def example_user_operations():
    """Example: User operations."""
    print("\n=== USER OPERATIONS ===")

    db = next(get_db())
    service = get_db_service(db)

    # Register/update user from Telegram
    user = service.register_user(
        user_id=123456789,
        first_name="Иван",
        last_name="Иванов",
        username="ivan_user",
        language_code="ru",
        is_premium=False
    )
    print(f"User registered: {user.first_name} (ID: {user.id})")

    # Get user
    user = service.get_user(123456789)
    print(f"User found: {user}")

    # Update phone
    user = service.update_user_phone(123456789, "+79001234567")
    print(f"Phone updated: {user.phone_number}")


def example_todo_operations():
    """Example: Todo operations."""
    print("\n=== TODO OPERATIONS ===")

    db = next(get_db())
    service = get_db_service(db)

    user_id = 123456789

    # Create todo
    todo = service.create_todo(
        user_id=user_id,
        title="Купить продукты",
        description="Молоко, хлеб, яйца",
        due_date=datetime.now() + timedelta(days=1),
        priority="high"
    )
    print(f"Todo created: {todo.title}")

    # Get todos for today
    todos_today = service.get_todos_for_today(user_id)
    print(f"Todos for today: {len(todos_today)}")

    # Get active todos
    active_todos = service.get_active_todos(user_id)
    print(f"Active todos: {len(active_todos)}")
    for todo in active_todos:
        print(f"  - {todo.title} (Priority: {todo.priority.value})")

    # Complete todo
    if active_todos:
        completed = service.complete_todo(active_todos[0].id)
        print(f"Completed: {completed.title}")

    # Get summary
    summary = service.get_todos_summary(user_id)
    print(f"Summary: {summary}")


def example_wishlist_operations():
    """Example: Wishlist operations."""
    print("\n=== WISHLIST OPERATIONS ===")

    db = next(get_db())
    service = get_db_service(db)

    user_id = 123456789

    # Add wish
    wish = service.add_wish(
        user_id=user_id,
        title="iPhone 15 Pro",
        description="Черный титан, 256GB",
        price=99999.00,
        url="https://example.com/iphone",
        priority="high"
    )
    print(f"Wish added: {wish.title} - {wish.price} RUB")

    # Get active wishes
    active_wishes = service.get_active_wishes(user_id)
    print(f"Active wishes: {len(active_wishes)}")
    for wish in active_wishes:
        print(f"  - {wish.title}: {wish.price} {wish.currency}")

    # Buy wish (creates purchase record)
    if active_wishes:
        bought = service.buy_wish(active_wishes[0].id, create_purchase=True)
        print(f"Bought: {bought.title}")


def example_purchase_operations():
    """Example: Purchase operations."""
    print("\n=== PURCHASE OPERATIONS ===")

    db = next(get_db())
    service = get_db_service(db)

    user_id = 123456789

    # Add purchase
    purchase = service.add_purchase(
        user_id=user_id,
        title="Продукты в Пятёрочке",
        amount=1250.50,
        category_name="Продукты",
        description="Молоко, хлеб, яйца, сыр"
    )
    print(f"Purchase added: {purchase.title} - {purchase.amount} RUB")

    # Get purchases for current month
    now = datetime.now()
    purchases = service.get_purchases_for_month(user_id, now.year, now.month)
    print(f"Purchases this month: {len(purchases)}")

    # Get spending summary
    summary = service.get_spending_summary(user_id)
    print(f"\nSpending summary:")
    print(f"  Total: {summary['total_amount']:.2f} RUB")
    print(f"  Purchases: {summary['total_count']}")
    print(f"  By category:")
    for cat_name, data in summary['by_category'].items():
        print(f"    {data['icon']} {cat_name}: {data['total']:.2f} RUB ({data['count']} purchases)")


def example_category_operations():
    """Example: Category operations."""
    print("\n=== CATEGORY OPERATIONS ===")

    db = next(get_db())
    service = get_db_service(db)

    user_id = 123456789

    # Get available categories
    categories = service.get_categories(user_id)
    print(f"Available categories: {len(categories)}")
    for cat in categories:
        print(f"  {cat.icon} {cat.name} {'(default)' if cat.is_default else '(custom)'}")

    # Create custom category
    custom_cat = service.create_category(
        user_id=user_id,
        name="Хобби",
        icon="🎨"
    )
    print(f"Custom category created: {custom_cat.icon} {custom_cat.name}")


def example_statistics():
    """Example: User statistics."""
    print("\n=== USER STATISTICS ===")

    db = next(get_db())
    service = get_db_service(db)

    user_id = 123456789

    stats = service.get_user_statistics(user_id)
    print(f"User statistics:")
    print(f"  Todos:")
    print(f"    Total: {stats['todos']['total']}")
    print(f"    Pending: {stats['todos']['pending']}")
    print(f"    Completed: {stats['todos']['completed']}")
    print(f"  Active wishes: {stats['active_wishes']}")
    print(f"  This month:")
    print(f"    Spent: {stats['current_month']['total_spent']:.2f} RUB")
    print(f"    Purchases: {stats['current_month']['purchases_count']}")


def main():
    """Run all examples."""
    setup_logger()

    print("\n" + "="*50)
    print("DATABASE USAGE EXAMPLES")
    print("="*50)

    try:
        example_user_operations()
        example_todo_operations()
        example_wishlist_operations()
        example_purchase_operations()
        example_category_operations()
        example_statistics()

        print("\n" + "="*50)
        print("ALL EXAMPLES COMPLETED SUCCESSFULLY!")
        print("="*50 + "\n")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
