"""
SQLAlchemy implementation of User repository.
Works with both SQLite and PostgreSQL.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from repositories.base_repository import BaseRepository
from models.user import User


class SQLAlchemyUserRepository(BaseRepository[User]):
    """
    User repository using SQLAlchemy ORM.
    Thread-safe and database-agnostic.
    """

    def __init__(self, db: Session):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy session
        """
        self.db = db

    async def get_by_id(self, id: int) -> Optional[User]:
        """Get user by ID."""
        return self.db.query(User).filter(User.id == id).first()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.

        Args:
            email: User email

        Returns:
            User if found, None otherwise
        """
        return self.db.query(User).filter(User.email == email).first()

    async def get_by_google_id(self, google_id: str) -> Optional[User]:
        """
        Get user by Google OAuth ID.

        Args:
            google_id: Google OAuth ID

        Returns:
            User if found, None otherwise
        """
        return self.db.query(User).filter(User.google_id == google_id).first()

    async def get_by_verification_token(self, token: str) -> Optional[User]:
        """
        Get user by email verification token.

        Args:
            token: Verification token (6-digit code)

        Returns:
            User if found, None otherwise
        """
        return self.db.query(User).filter(User.verification_token == token).first()

    async def get_by_verification_link_token(self, token: str) -> Optional[User]:
        """
        Get user by email verification link token (magic link).

        Args:
            token: Verification link token (UUID)

        Returns:
            User if found, None otherwise
        """
        return self.db.query(User).filter(User.verification_link_token == token).first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all users with pagination."""
        return self.db.query(User).offset(skip).limit(limit).all()

    async def create(self, entity_data: Dict[str, Any]) -> User:
        """
        Create new user.

        Args:
            entity_data: User attributes (email, password_hash, etc.)

        Returns:
            Created user with ID assigned
        """
        user = User(**entity_data)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    async def update(self, id: int, updates: Dict[str, Any]) -> User:
        """
        Update user by ID.

        Args:
            id: User ID
            updates: Fields to update

        Returns:
            Updated user

        Raises:
            ValueError: If user not found
        """
        user = await self.get_by_id(id)
        if not user:
            raise ValueError(f"User with id {id} not found")

        for key, value in updates.items():
            if hasattr(user, key):
                setattr(user, key, value)

        self.db.commit()
        self.db.refresh(user)
        return user

    async def delete(self, id: int) -> bool:
        """
        Delete user by ID.

        Args:
            id: User ID

        Returns:
            True if deleted, False if not found
        """
        user = await self.get_by_id(id)
        if not user:
            return False

        self.db.delete(user)
        self.db.commit()
        return True

    async def filter_by(self, skip: int = 0, limit: int = 100, **filters) -> List[User]:
        """
        Filter users by criteria.

        Args:
            skip: Number to skip
            limit: Maximum to return
            **filters: Field-value pairs (e.g., email_verified=True)

        Returns:
            List of matching users
        """
        query = self.db.query(User)

        for key, value in filters.items():
            if hasattr(User, key):
                query = query.filter(getattr(User, key) == value)

        return query.offset(skip).limit(limit).all()

    async def count(self, **filters) -> int:
        """
        Count users matching criteria.

        Args:
            **filters: Field-value pairs

        Returns:
            Count of matching users
        """
        query = self.db.query(func.count(User.id))

        for key, value in filters.items():
            if hasattr(User, key):
                query = query.filter(getattr(User, key) == value)

        return query.scalar()

    async def exists(self, **filters) -> bool:
        """
        Check if user exists matching criteria.

        Args:
            **filters: Field-value pairs

        Returns:
            True if exists, False otherwise
        """
        count = await self.count(**filters)
        return count > 0

    async def update_credits(self, id: int, amount: float) -> User:
        """
        Update user credits (add or subtract).

        Args:
            id: User ID
            amount: Amount to add (positive) or subtract (negative)

        Returns:
            Updated user

        Raises:
            ValueError: If user not found or insufficient credits
        """
        user = await self.get_by_id(id)
        if not user:
            raise ValueError(f"User with id {id} not found")

        new_balance = user.credits + amount
        if new_balance < 0:
            raise ValueError(f"Insufficient credits. Current: {user.credits}, Requested: {amount}")

        user.credits = new_balance
        self.db.commit()
        self.db.refresh(user)
        return user

    async def get_unverified_users_older_than(self, days: int) -> List[User]:
        """
        Get unverified users older than specified days.
        Used for cleanup job.

        Args:
            days: Number of days threshold

        Returns:
            List of old unverified users
        """
        from datetime import datetime, timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days)

        return self.db.query(User).filter(
            User.email_verified == False,
            User.created_at < cutoff_date
        ).all()
