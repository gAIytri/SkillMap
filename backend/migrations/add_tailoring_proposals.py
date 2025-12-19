"""
Migration: Add tailoring_proposals table

Stores structured proposals for resume tailoring before execution.

Run with: python migrations/add_tailoring_proposals.py
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from config.database import engine, SessionLocal
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate():
    """Add tailoring_proposals table"""
    db = SessionLocal()
    try:
        logger.info("Creating tailoring_proposals table...")

        # Create tailoring_proposals table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS tailoring_proposals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                job_description TEXT NOT NULL,
                proposal JSON NOT NULL,
                user_approved BOOLEAN NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                updated_at TIMESTAMP
            )
        """))

        # Create indexes for better query performance
        db.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_tailoring_proposals_project_id
            ON tailoring_proposals(project_id)
        """))

        db.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_tailoring_proposals_user_id
            ON tailoring_proposals(user_id)
        """))

        db.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_tailoring_proposals_approved
            ON tailoring_proposals(user_approved)
        """))

        db.commit()
        logger.info("✅ tailoring_proposals table created successfully!")

    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    logger.info("Starting migration: Add tailoring_proposals table")
    migrate()
    logger.info("Migration completed!")
