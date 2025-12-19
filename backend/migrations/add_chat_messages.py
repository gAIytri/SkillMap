"""
Migration: Add chat_messages table for storing conversation history

Run with: python migrations/add_chat_messages.py
"""
import sys
from pathlib import Path

# Add parent directory to path to import from project
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from config.database import engine, SessionLocal
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate():
    """Add chat_messages table"""
    db = SessionLocal()
    try:
        logger.info("Creating chat_messages table...")

        # Drop table if exists (for clean recreation)
        db.execute(text("DROP TABLE IF EXISTS chat_messages"))

        # Create chat_messages table with autoincrement
        db.execute(text("""
            CREATE TABLE chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                role VARCHAR(50) NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
            )
        """))

        # Create indexes for better query performance
        db.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_chat_messages_project_id ON chat_messages(project_id)
        """))

        db.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_chat_messages_user_id ON chat_messages(user_id)
        """))

        db.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_chat_messages_created_at ON chat_messages(created_at)
        """))

        db.commit()
        logger.info("✅ chat_messages table created successfully!")

    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    logger.info("Starting migration: Add chat_messages table")
    migrate()
    logger.info("Migration completed!")
