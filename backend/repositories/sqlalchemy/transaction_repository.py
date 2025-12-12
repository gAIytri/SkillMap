"""
SQLAlchemy implementation of Credit Transaction repository.
Works with both SQLite and PostgreSQL.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime

from repositories.base_repository import BaseRepository
from models.credit_transaction import CreditTransaction


class SQLAlchemyTransactionRepository(BaseRepository[CreditTransaction]):
    """
    Credit Transaction repository using SQLAlchemy ORM.
    Handles transaction CRUD and analytics queries.
    """

    def __init__(self, db: Session):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy session
        """
        self.db = db

    async def get_by_id(self, id: int) -> Optional[CreditTransaction]:
        """Get transaction by ID."""
        return self.db.query(CreditTransaction).filter(CreditTransaction.id == id).first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[CreditTransaction]:
        """Get all transactions with pagination."""
        return self.db.query(CreditTransaction)\
            .order_by(desc(CreditTransaction.created_at))\
            .offset(skip)\
            .limit(limit)\
            .all()

    async def get_by_user(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        transaction_type: Optional[str] = None
    ) -> List[CreditTransaction]:
        """
        Get all transactions for a specific user.

        Args:
            user_id: User ID
            skip: Number to skip
            limit: Maximum to return
            transaction_type: Optional filter by type (PURCHASE, TAILOR, etc.)

        Returns:
            List of user's transactions
        """
        query = self.db.query(CreditTransaction)\
            .filter(CreditTransaction.user_id == user_id)

        if transaction_type:
            query = query.filter(CreditTransaction.transaction_type == transaction_type)

        return query.order_by(desc(CreditTransaction.created_at))\
            .offset(skip)\
            .limit(limit)\
            .all()

    async def get_by_stripe_session(self, stripe_session_id: str) -> Optional[CreditTransaction]:
        """
        Get transaction by Stripe session ID.
        Used for idempotency check in webhooks.

        Args:
            stripe_session_id: Stripe checkout session ID

        Returns:
            Transaction if found, None otherwise
        """
        return self.db.query(CreditTransaction)\
            .filter(CreditTransaction.stripe_session_id == stripe_session_id)\
            .first()

    async def create(self, entity_data: Dict[str, Any]) -> CreditTransaction:
        """
        Create new credit transaction.

        Args:
            entity_data: Transaction attributes

        Returns:
            Created transaction with ID assigned
        """
        transaction = CreditTransaction(**entity_data)
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    async def update(self, id: int, updates: Dict[str, Any]) -> CreditTransaction:
        """
        Update transaction by ID.
        Note: Transactions are typically immutable, use with caution.

        Args:
            id: Transaction ID
            updates: Fields to update

        Returns:
            Updated transaction

        Raises:
            ValueError: If transaction not found
        """
        transaction = await self.get_by_id(id)
        if not transaction:
            raise ValueError(f"Transaction with id {id} not found")

        for key, value in updates.items():
            if hasattr(transaction, key):
                setattr(transaction, key, value)

        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    async def delete(self, id: int) -> bool:
        """
        Delete transaction by ID.
        Note: Transactions should rarely be deleted, use with caution.

        Args:
            id: Transaction ID

        Returns:
            True if deleted, False if not found
        """
        transaction = await self.get_by_id(id)
        if not transaction:
            return False

        self.db.delete(transaction)
        self.db.commit()
        return True

    async def filter_by(self, skip: int = 0, limit: int = 100, **filters) -> List[CreditTransaction]:
        """
        Filter transactions by criteria.

        Args:
            skip: Number to skip
            limit: Maximum to return
            **filters: Field-value pairs

        Returns:
            List of matching transactions
        """
        query = self.db.query(CreditTransaction)

        for key, value in filters.items():
            if hasattr(CreditTransaction, key):
                query = query.filter(getattr(CreditTransaction, key) == value)

        return query.order_by(desc(CreditTransaction.created_at))\
            .offset(skip)\
            .limit(limit)\
            .all()

    async def count(self, **filters) -> int:
        """
        Count transactions matching criteria.

        Args:
            **filters: Field-value pairs

        Returns:
            Count of matching transactions
        """
        query = self.db.query(func.count(CreditTransaction.id))

        for key, value in filters.items():
            if hasattr(CreditTransaction, key):
                query = query.filter(getattr(CreditTransaction, key) == value)

        return query.scalar()

    async def exists(self, **filters) -> bool:
        """
        Check if transaction exists matching criteria.

        Args:
            **filters: Field-value pairs

        Returns:
            True if exists, False otherwise
        """
        count = await self.count(**filters)
        return count > 0

    async def get_total_credits_purchased(self, user_id: int) -> float:
        """
        Get total credits purchased by user.

        Args:
            user_id: User ID

        Returns:
            Total credits purchased (sum of PURCHASE transactions)
        """
        result = self.db.query(func.sum(CreditTransaction.amount))\
            .filter(
                CreditTransaction.user_id == user_id,
                CreditTransaction.transaction_type == "PURCHASE"
            )\
            .scalar()

        return result or 0.0

    async def get_total_credits_used(self, user_id: int) -> float:
        """
        Get total credits used by user.

        Args:
            user_id: User ID

        Returns:
            Total credits used (sum of negative transactions)
        """
        result = self.db.query(func.sum(CreditTransaction.amount))\
            .filter(
                CreditTransaction.user_id == user_id,
                CreditTransaction.amount < 0
            )\
            .scalar()

        return abs(result) if result else 0.0

    async def get_total_tokens_used(self, user_id: int) -> int:
        """
        Get total tokens used by user.

        Args:
            user_id: User ID

        Returns:
            Total tokens used
        """
        result = self.db.query(func.sum(CreditTransaction.tokens_used))\
            .filter(
                CreditTransaction.user_id == user_id,
                CreditTransaction.tokens_used.isnot(None)
            )\
            .scalar()

        return result or 0

    async def get_tailoring_count(self, user_id: Optional[int] = None) -> int:
        """
        Get count of tailoring operations.

        Args:
            user_id: Optional user ID filter

        Returns:
            Count of TAILOR transactions
        """
        query = self.db.query(func.count(CreditTransaction.id))\
            .filter(CreditTransaction.transaction_type == "TAILOR")

        if user_id:
            query = query.filter(CreditTransaction.user_id == user_id)

        return query.scalar() or 0

    async def get_transaction_stats_by_type(self, user_id: Optional[int] = None) -> Dict[str, int]:
        """
        Get transaction count grouped by type.

        Args:
            user_id: Optional user ID filter

        Returns:
            Dictionary with type as key and count as value
        """
        query = self.db.query(
            CreditTransaction.transaction_type,
            func.count(CreditTransaction.id)
        )

        if user_id:
            query = query.filter(CreditTransaction.user_id == user_id)

        results = query.group_by(CreditTransaction.transaction_type).all()

        return {type_name: count for type_name, count in results}

    async def get_recent_transactions(
        self,
        user_id: int,
        days: int = 30,
        limit: int = 10
    ) -> List[CreditTransaction]:
        """
        Get recent transactions within specified days.

        Args:
            user_id: User ID
            days: Number of days to look back
            limit: Maximum to return

        Returns:
            List of recent transactions
        """
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days)

        return self.db.query(CreditTransaction)\
            .filter(
                CreditTransaction.user_id == user_id,
                CreditTransaction.created_at >= cutoff_date
            )\
            .order_by(desc(CreditTransaction.created_at))\
            .limit(limit)\
            .all()

    async def get_transactions_by_project(self, project_id: int) -> List[CreditTransaction]:
        """
        Get all transactions for a specific project.

        Args:
            project_id: Project ID

        Returns:
            List of project transactions
        """
        return self.db.query(CreditTransaction)\
            .filter(CreditTransaction.project_id == project_id)\
            .order_by(desc(CreditTransaction.created_at))\
            .all()
