"""
SQLAlchemy implementation of Project repository.
Works with both SQLite and PostgreSQL.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime

from repositories.base_repository import BaseRepository
from models.project import Project


class SQLAlchemyProjectRepository(BaseRepository[Project]):
    """
    Project repository using SQLAlchemy ORM.
    Handles project CRUD, version history, and relationships.
    """

    def __init__(self, db: Session):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy session
        """
        self.db = db

    async def get_by_id(self, id: int) -> Optional[Project]:
        """Get project by ID."""
        return self.db.query(Project).filter(Project.id == id).first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Project]:
        """Get all projects with pagination."""
        return self.db.query(Project).offset(skip).limit(limit).all()

    async def get_by_user(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        order_by: str = "updated_at"
    ) -> List[Project]:
        """
        Get all projects for a specific user.

        Args:
            user_id: User ID
            skip: Number to skip
            limit: Maximum to return
            order_by: Field to order by (default: updated_at)

        Returns:
            List of user's projects
        """
        query = self.db.query(Project).filter(Project.user_id == user_id)

        # Apply ordering
        if order_by == "updated_at":
            query = query.order_by(desc(Project.updated_at))
        elif order_by == "created_at":
            query = query.order_by(desc(Project.created_at))
        elif order_by == "project_name":
            query = query.order_by(Project.project_name)

        return query.offset(skip).limit(limit).all()

    async def create(self, entity_data: Dict[str, Any]) -> Project:
        """
        Create new project.

        Args:
            entity_data: Project attributes

        Returns:
            Created project with ID assigned
        """
        # Set default values
        if "version_history" not in entity_data:
            entity_data["version_history"] = {}
        if "current_versions" not in entity_data:
            entity_data["current_versions"] = {}
        if "tailoring_history" not in entity_data:
            entity_data["tailoring_history"] = []

        project = Project(**entity_data)
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    async def update(self, id: int, updates: Dict[str, Any]) -> Project:
        """
        Update project by ID.

        Args:
            id: Project ID
            updates: Fields to update

        Returns:
            Updated project

        Raises:
            ValueError: If project not found
        """
        project = await self.get_by_id(id)
        if not project:
            raise ValueError(f"Project with id {id} not found")

        # Handle JSON column updates
        json_columns = ["resume_json", "version_history", "current_versions", "tailoring_history"]

        for key, value in updates.items():
            if hasattr(project, key):
                setattr(project, key, value)

                # Mark JSON columns as modified for SQLAlchemy to detect changes
                if key in json_columns:
                    from sqlalchemy.orm.attributes import flag_modified
                    flag_modified(project, key)

        # Update timestamp
        project.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(project)
        return project

    async def delete(self, id: int) -> bool:
        """
        Delete project by ID.

        Args:
            id: Project ID

        Returns:
            True if deleted, False if not found
        """
        project = await self.get_by_id(id)
        if not project:
            return False

        self.db.delete(project)
        self.db.commit()
        return True

    async def filter_by(self, skip: int = 0, limit: int = 100, **filters) -> List[Project]:
        """
        Filter projects by criteria.

        Args:
            skip: Number to skip
            limit: Maximum to return
            **filters: Field-value pairs

        Returns:
            List of matching projects
        """
        query = self.db.query(Project)

        for key, value in filters.items():
            if hasattr(Project, key):
                query = query.filter(getattr(Project, key) == value)

        return query.offset(skip).limit(limit).all()

    async def count(self, **filters) -> int:
        """
        Count projects matching criteria.

        Args:
            **filters: Field-value pairs

        Returns:
            Count of matching projects
        """
        query = self.db.query(func.count(Project.id))

        for key, value in filters.items():
            if hasattr(Project, key):
                query = query.filter(getattr(Project, key) == value)

        return query.scalar()

    async def exists(self, **filters) -> bool:
        """
        Check if project exists matching criteria.

        Args:
            **filters: Field-value pairs

        Returns:
            True if exists, False otherwise
        """
        count = await self.count(**filters)
        return count > 0

    async def check_duplicate(
        self,
        user_id: int,
        project_name: str,
        seconds: int = 5
    ) -> Optional[Project]:
        """
        Check for duplicate project created within time window.
        Used to prevent double-click submissions.

        Args:
            user_id: User ID
            project_name: Project name
            seconds: Time window in seconds

        Returns:
            Recent project if found, None otherwise
        """
        from datetime import timedelta

        cutoff_time = datetime.utcnow() - timedelta(seconds=seconds)

        return self.db.query(Project).filter(
            Project.user_id == user_id,
            Project.project_name == project_name,
            Project.created_at >= cutoff_time
        ).first()

    async def update_section_order(self, id: int, section_order: List[str]) -> Project:
        """
        Update section order in resume JSON.

        Args:
            id: Project ID
            section_order: New section order

        Returns:
            Updated project

        Raises:
            ValueError: If project not found
        """
        project = await self.get_by_id(id)
        if not project:
            raise ValueError(f"Project with id {id} not found")

        if project.resume_json:
            project.resume_json["section_order"] = section_order

            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(project, "resume_json")

            project.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(project)

        return project

    async def create_version(
        self,
        id: int,
        section_name: str,
        section_data: Any
    ) -> Project:
        """
        Create new version for a section.

        Args:
            id: Project ID
            section_name: Section name (e.g., "professional_summary")
            section_data: New section data

        Returns:
            Updated project with new version

        Raises:
            ValueError: If project not found
        """
        project = await self.get_by_id(id)
        if not project:
            raise ValueError(f"Project with id {id} not found")

        # Initialize version structures if needed
        if not project.version_history:
            project.version_history = {}
        if not project.current_versions:
            project.current_versions = {}

        # Get current version number
        current_version = project.current_versions.get(section_name, 0)
        new_version = current_version + 1

        # Store new version
        if section_name not in project.version_history:
            project.version_history[section_name] = {}

        project.version_history[section_name][str(new_version)] = section_data
        project.current_versions[section_name] = new_version

        # Mark as modified
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(project, "version_history")
        flag_modified(project, "current_versions")

        project.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(project)

        return project

    async def restore_version(
        self,
        id: int,
        section_name: str,
        version_number: int
    ) -> Project:
        """
        Restore a specific version of a section.

        Args:
            id: Project ID
            section_name: Section name
            version_number: Version to restore

        Returns:
            Updated project

        Raises:
            ValueError: If project, section, or version not found
        """
        project = await self.get_by_id(id)
        if not project:
            raise ValueError(f"Project with id {id} not found")

        if section_name not in project.version_history:
            raise ValueError(f"Section '{section_name}' has no version history")

        if str(version_number) not in project.version_history[section_name]:
            raise ValueError(f"Version {version_number} not found for section '{section_name}'")

        # Get version data
        version_data = project.version_history[section_name][str(version_number)]

        # Create new version from old data
        return await self.create_version(id, section_name, version_data)

    async def clear_version_history(self, id: int) -> Project:
        """
        Clear all version history for a project.
        Used when replacing resume.

        Args:
            id: Project ID

        Returns:
            Updated project

        Raises:
            ValueError: If project not found
        """
        project = await self.get_by_id(id)
        if not project:
            raise ValueError(f"Project with id {id} not found")

        project.version_history = {}
        project.current_versions = {}

        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(project, "version_history")
        flag_modified(project, "current_versions")

        project.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(project)

        return project

    async def add_tailoring_session(
        self,
        id: int,
        tailoring_data: Dict[str, Any],
        max_history: int = 10
    ) -> Project:
        """
        Add tailoring session to history.

        Args:
            id: Project ID
            tailoring_data: Session data (timestamp, resume_json, job_description, changes)
            max_history: Maximum number of sessions to keep

        Returns:
            Updated project

        Raises:
            ValueError: If project not found
        """
        project = await self.get_by_id(id)
        if not project:
            raise ValueError(f"Project with id {id} not found")

        if not project.tailoring_history:
            project.tailoring_history = []

        # Add timestamp
        tailoring_data["timestamp"] = datetime.utcnow().isoformat()

        # Add to history
        project.tailoring_history.append(tailoring_data)

        # Keep only last N sessions
        if len(project.tailoring_history) > max_history:
            project.tailoring_history = project.tailoring_history[-max_history:]

        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(project, "tailoring_history")

        project.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(project)

        return project
