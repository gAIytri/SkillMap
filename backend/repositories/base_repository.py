"""
Abstract base repository - Database agnostic interface.
All concrete implementations must inherit from this.
"""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Optional, List, Dict, Any

T = TypeVar('T')


class BaseRepository(ABC, Generic[T]):
    """
    Abstract base repository providing common data access methods.

    Type parameter T represents the model type (User, Project, etc.)
    """

    @abstractmethod
    async def get_by_id(self, id: int) -> Optional[T]:
        """
        Get entity by primary key ID.

        Args:
            id: Primary key ID

        Returns:
            Entity if found, None otherwise
        """
        pass

    @abstractmethod
    async def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        """
        Get all entities with pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of entities
        """
        pass

    @abstractmethod
    async def create(self, entity_data: Dict[str, Any]) -> T:
        """
        Create new entity.

        Args:
            entity_data: Dictionary of entity attributes

        Returns:
            Created entity with ID assigned
        """
        pass

    @abstractmethod
    async def update(self, id: int, updates: Dict[str, Any]) -> T:
        """
        Update entity by ID.

        Args:
            id: Primary key ID
            updates: Dictionary of fields to update

        Returns:
            Updated entity

        Raises:
            ValueError: If entity not found
        """
        pass

    @abstractmethod
    async def delete(self, id: int) -> bool:
        """
        Delete entity by ID.

        Args:
            id: Primary key ID

        Returns:
            True if deleted, False if not found
        """
        pass

    @abstractmethod
    async def filter_by(self, skip: int = 0, limit: int = 100, **filters) -> List[T]:
        """
        Filter entities by criteria.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            **filters: Field-value pairs to filter by

        Returns:
            List of matching entities
        """
        pass

    @abstractmethod
    async def count(self, **filters) -> int:
        """
        Count entities matching criteria.

        Args:
            **filters: Field-value pairs to filter by

        Returns:
            Count of matching entities
        """
        pass

    @abstractmethod
    async def exists(self, **filters) -> bool:
        """
        Check if entity exists matching criteria.

        Args:
            **filters: Field-value pairs to filter by

        Returns:
            True if exists, False otherwise
        """
        pass
