"""
Repository Factory - Auto-detects database type and returns correct implementation.
This is the key to easy database switching (SQLite <-> PostgreSQL).
"""
from typing import Optional
from sqlalchemy.orm import Session

from repositories.base_repository import BaseRepository
from repositories.sqlalchemy.user_repository import SQLAlchemyUserRepository
from repositories.sqlalchemy.project_repository import SQLAlchemyProjectRepository
from repositories.sqlalchemy.transaction_repository import SQLAlchemyTransactionRepository
from repositories.chat_repository import ChatRepository
from repositories.proposal_repository import ProposalRepository


class RepositoryFactory:
    """
    Factory for creating repository instances.
    Automatically selects correct implementation based on database configuration.

    Usage:
        # In router/service
        user_repo = RepositoryFactory.get_user_repository(db)
        user = await user_repo.get_by_id(1)
    """

    @staticmethod
    def get_user_repository(db: Session) -> BaseRepository:
        """
        Get User repository instance.

        Args:
            db: Database session (required for SQLAlchemy)

        Returns:
            UserRepository implementation

        Raises:
            ValueError: If db session is None

        Example:
            >>> user_repo = RepositoryFactory.get_user_repository(db)
            >>> user = await user_repo.get_by_email("user@example.com")
        """
        if db is None:
            raise ValueError("Database session is required")

        return SQLAlchemyUserRepository(db)

    @staticmethod
    def get_project_repository(db: Session) -> BaseRepository:
        """
        Get Project repository instance.

        Args:
            db: Database session (required for SQLAlchemy)

        Returns:
            ProjectRepository implementation

        Raises:
            ValueError: If db session is None

        Example:
            >>> project_repo = RepositoryFactory.get_project_repository(db)
            >>> projects = await project_repo.get_by_user(user_id=1)
        """
        if db is None:
            raise ValueError("Database session is required")

        return SQLAlchemyProjectRepository(db)

    @staticmethod
    def get_transaction_repository(db: Session) -> BaseRepository:
        """
        Get Transaction repository instance.

        Args:
            db: Database session (required for SQLAlchemy)

        Returns:
            TransactionRepository implementation

        Raises:
            ValueError: If db session is None

        Example:
            >>> tx_repo = RepositoryFactory.get_transaction_repository(db)
            >>> transactions = await tx_repo.get_by_user(user_id=1, limit=10)
        """
        if db is None:
            raise ValueError("Database session is required")

        return SQLAlchemyTransactionRepository(db)

    @staticmethod
    def get_chat_repository(db: Session) -> ChatRepository:
        """
        Get Chat repository instance.

        Args:
            db: Database session (required for SQLAlchemy)

        Returns:
            ChatRepository implementation

        Raises:
            ValueError: If db session is None

        Example:
            >>> chat_repo = RepositoryFactory.get_chat_repository(db)
            >>> messages = await chat_repo.get_project_messages(project_id=1)
        """
        if db is None:
            raise ValueError("Database session is required")

        return ChatRepository(db)

    @staticmethod
    def get_proposal_repository(db: Session) -> ProposalRepository:
        """
        Get Proposal repository instance.

        Args:
            db: Database session (required for SQLAlchemy)

        Returns:
            ProposalRepository implementation

        Raises:
            ValueError: If db session is None

        Example:
            >>> proposal_repo = RepositoryFactory.get_proposal_repository(db)
            >>> proposal = await proposal_repo.get_latest_proposal(project_id=1)
        """
        if db is None:
            raise ValueError("Database session is required")

        return ProposalRepository(db)


# Convenience aliases for cleaner imports
def get_user_repo(db: Session) -> BaseRepository:
    """Convenience function for getting user repository."""
    return RepositoryFactory.get_user_repository(db)


def get_project_repo(db: Session) -> BaseRepository:
    """Convenience function for getting project repository."""
    return RepositoryFactory.get_project_repository(db)


def get_transaction_repo(db: Session) -> BaseRepository:
    """Convenience function for getting transaction repository."""
    return RepositoryFactory.get_transaction_repository(db)


def get_chat_repo(db: Session) -> ChatRepository:
    """Convenience function for getting chat repository."""
    return RepositoryFactory.get_chat_repository(db)


def get_proposal_repo(db: Session) -> ProposalRepository:
    """Convenience function for getting proposal repository."""
    return RepositoryFactory.get_proposal_repository(db)
