"""Database management script."""
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.logger import setup_logger
from database.base import init_db, engine, Base
from database.init_data import init_default_data

logger = logging.getLogger("NoteX.ManageDB")


def create_tables():
    """Create all database tables."""
    try:
        logger.info("Creating database tables...")
        init_db()
        logger.info("✅ Database tables created successfully")
    except Exception as e:
        logger.error(f"❌ Error creating tables: {e}")
        raise


def drop_tables():
    """Drop all database tables. USE WITH CAUTION!"""
    try:
        logger.warning("⚠️  Dropping all database tables...")
        response = input("Are you sure? This will delete ALL data! (yes/no): ")
        if response.lower() == 'yes':
            Base.metadata.drop_all(bind=engine)
            logger.info("✅ All tables dropped")
        else:
            logger.info("Operation cancelled")
    except Exception as e:
        logger.error(f"❌ Error dropping tables: {e}")
        raise


def reset_database():
    """Reset database - drop and recreate all tables."""
    try:
        logger.warning("⚠️  Resetting database...")
        response = input("This will DELETE ALL data and recreate tables. Continue? (yes/no): ")
        if response.lower() == 'yes':
            Base.metadata.drop_all(bind=engine)
            logger.info("Tables dropped")
            init_db()
            logger.info("Tables created")
            init_default_data()
            logger.info("✅ Database reset completed successfully")
        else:
            logger.info("Operation cancelled")
    except Exception as e:
        logger.error(f"❌ Error resetting database: {e}")
        raise


def init_data():
    """Initialize default data."""
    try:
        logger.info("Initializing default data...")
        init_default_data()
        logger.info("✅ Default data initialized")
    except Exception as e:
        logger.error(f"❌ Error initializing data: {e}")
        raise


def show_help():
    """Show available commands."""
    print("""
Database Management Commands:

    create      - Create all database tables
    drop        - Drop all database tables (DANGEROUS!)
    reset       - Drop and recreate all tables (DANGEROUS!)
    init        - Initialize default data (categories, etc.)
    help        - Show this help message

Usage:
    python -m database.manage <command>

Examples:
    python -m database.manage create
    python -m database.manage reset
    python -m database.manage init
""")


def main():
    """Main entry point."""
    setup_logger()

    if len(sys.argv) < 2:
        show_help()
        return

    command = sys.argv[1].lower()

    commands = {
        'create': create_tables,
        'drop': drop_tables,
        'reset': reset_database,
        'init': init_data,
        'help': show_help,
    }

    if command in commands:
        commands[command]()
    else:
        logger.error(f"Unknown command: {command}")
        show_help()


if __name__ == "__main__":
    main()
