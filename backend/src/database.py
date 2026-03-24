"""
Database connection and session management.
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
import logging

from .config.settings import get_settings
from .models.base import Base

logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()

# Create engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables and run safe column migrations."""
    try:
        # Import all models to register them with Base
        from .models import (
            website, snapshot, change, feature,
            classification, notification, training, user,
            notification_settings
        )

        # Create all tables (no-op for existing tables)
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")

        # Safe migrations — add missing columns if they don't exist yet
        _run_migrations()
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


def _run_migrations():
    """Apply incremental schema changes safely (idempotent)."""
    migrations = [
        # users table — add columns introduced after initial schema
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS name VARCHAR(100) NOT NULL DEFAULT ''",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(50)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS bio VARCHAR(500)",
        # Drop old/removed columns
        "ALTER TABLE users DROP COLUMN IF EXISTS username",
        "ALTER TABLE users DROP COLUMN IF EXISTS is_admin",
        "ALTER TABLE users DROP COLUMN IF EXISTS role",
        # websites — add user_id if missing
        "ALTER TABLE monitored_websites ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id) ON DELETE CASCADE",
        # notifications — add user_id if missing (legacy support)
        "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS user_id INTEGER",
        # Backfill user_id on notifications that are missing it (via website ownership chain)
        """
        UPDATE notifications n
        SET user_id = mw.user_id
        FROM changes c
        JOIN snapshots s ON c.current_snapshot_id = s.id
        JOIN monitored_websites mw ON s.website_id = mw.id
        WHERE n.change_id = c.id
          AND n.user_id IS NULL
          AND mw.user_id IS NOT NULL
        """,
    ]
    with engine.connect() as conn:
        for sql in migrations:
            try:
                conn.execute(text(sql))
            except Exception as e:
                logger.warning(f"Migration skipped ({e})")
        conn.commit()
    logger.info("Database migrations applied")


def check_db_connection() -> bool:
    """Check if database connection is working."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


def get_db() -> Session:
    """Get database session for dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """Get database session as context manager."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
