"""Initialize database with default data."""
import logging
from sqlalchemy.orm import Session

from database.base import SessionLocal
from database.models import Category

logger = logging.getLogger("NoteX.InitDB")


DEFAULT_CATEGORIES = [
    {"name": "Продукты", "icon": "🛒", "is_default": True},
    {"name": "Транспорт", "icon": "🚗", "is_default": True},
    {"name": "Одежда", "icon": "👕", "is_default": True},
    {"name": "Техника", "icon": "💻", "is_default": True},
    {"name": "Развлечения", "icon": "🎮", "is_default": True},
    {"name": "Здоровье", "icon": "💊", "is_default": True},
    {"name": "Образование", "icon": "📚", "is_default": True},
    {"name": "Дом и быт", "icon": "🏠", "is_default": True},
    {"name": "Связь", "icon": "📱", "is_default": True},
    {"name": "Красота", "icon": "💄", "is_default": True},
    {"name": "Путешествия", "icon": "✈️", "is_default": True},
    {"name": "Другое", "icon": "📦", "is_default": True},
]


def create_default_categories(db: Session):
    """Create default categories if they don't exist."""
    try:
        # Check if default categories already exist
        existing_count = db.query(Category).filter(Category.is_default == True).count()

        if existing_count > 0:
            logger.info(f"Default categories already exist ({existing_count} found)")
            return

        # Create default categories
        for cat_data in DEFAULT_CATEGORIES:
            category = Category(
                user_id=None,  # System categories don't belong to any user
                **cat_data
            )
            db.add(category)

        db.commit()
        logger.info(f"Created {len(DEFAULT_CATEGORIES)} default categories")

    except Exception as e:
        logger.error(f"Error creating default categories: {e}")
        db.rollback()
        raise


def init_default_data():
    """Initialize all default data."""
    db = SessionLocal()
    try:
        logger.info("Initializing default data...")
        create_default_categories(db)
        logger.info("Default data initialization completed")
    except Exception as e:
        logger.error(f"Error initializing default data: {e}")
        raise
    finally:
        db.close()
