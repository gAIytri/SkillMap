"""
Project Service - Business logic for project operations.

This service handles all project-related business logic including CRUD operations,
ownership verification, and integration with repositories, version control, and PDF generation.
"""
from typing import List, Optional
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import logging

from models.project import Project
from models.base_resume import BaseResume
from repositories.factory import RepositoryFactory
from schemas.project import ProjectCreate, ProjectUpdate
from services.version_service import VersionService
from services.pdf_service import PDFService

logger = logging.getLogger(__name__)


class ProjectService:
    """
    Service layer for project operations.

    Provides business logic for project management including ownership checks,
    validation, and coordination with other services.
    """

    def __init__(self, db: Session):
        """
        Initialize service with database session.

        Args:
            db: SQLAlchemy session
        """
        self.db = db
        self.project_repo = RepositoryFactory.get_project_repository(db)
        self.user_repo = RepositoryFactory.get_user_repository(db)

    async def list_projects(self, user_id: int, skip: int = 0, limit: int = 100) -> List[Project]:
        """
        Get all projects for a user.

        Args:
            user_id: User ID
            skip: Number to skip (pagination)
            limit: Maximum to return

        Returns:
            List of user's projects
        """
        projects = await self.project_repo.get_by_user(
            user_id=user_id,
            skip=skip,
            limit=limit,
            order_by="updated_at"
        )

        logger.info(f"📋 Retrieved {len(projects)} projects for user {user_id}")
        return projects

    async def get_project(self, project_id: int, user_id: int) -> Project:
        """
        Get a specific project with ownership verification.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)

        Returns:
            Project instance

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        project = await self.project_repo.get_by_id(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )

        # Verify ownership
        if project.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this project"
            )

        return project

    async def create_project(self, user_id: int, project_data: ProjectCreate) -> Project:
        """
        Create a new project from user's base resume.

        Args:
            user_id: User ID
            project_data: Project creation data

        Returns:
            Created project

        Raises:
            HTTPException: If base resume not found or duplicate detected
        """
        # Get user's base resume
        base_resume = self.db.query(BaseResume).filter(
            BaseResume.user_id == user_id
        ).first()

        if not base_resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Base resume not found. Please upload a base resume first."
            )

        # Check for duplicate project names (prevent accidental duplicate clicks)
        # Only check recent projects created in the last 5 seconds
        duplicate = await self.project_repo.check_duplicate(
            user_id=user_id,
            project_name=project_data.project_name,
            seconds=5
        )

        if duplicate:
            logger.info(f"⏭️  Duplicate project detected, returning existing project {duplicate.id}")
            return duplicate

        # Create new project - Copy base_resume content
        project_dict = {
            "user_id": user_id,
            "project_name": project_data.project_name,
            "job_description": project_data.job_description,
            "base_resume_id": base_resume.id,
            # Copy DOCX + JSON data from base_resume
            "original_docx": base_resume.original_docx,
            "resume_json": base_resume.resume_json,
            "doc_metadata": base_resume.doc_metadata,
            "original_filename": base_resume.original_filename
        }

        project = await self.project_repo.create(project_dict)

        logger.info(f"✅ Created project {project.id} for user {user_id}")
        return project

    async def update_project(
        self,
        project_id: int,
        user_id: int,
        project_update: ProjectUpdate
    ) -> Project:
        """
        Update a project.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)
            project_update: Update data

        Returns:
            Updated project

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        # Build update dictionary
        updates = {}

        if project_update.project_name is not None:
            updates["project_name"] = project_update.project_name

        if project_update.job_description is not None:
            updates["job_description"] = project_update.job_description

        if project_update.resume_json is not None:
            updates["resume_json"] = project_update.resume_json

        # Update using repository
        project = await self.project_repo.update(project_id, updates)

        logger.info(f"✅ Updated project {project_id}")
        return project

    async def delete_project(self, project_id: int, user_id: int) -> None:
        """
        Delete a project.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        # Delete using repository
        deleted = await self.project_repo.delete(project_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete project"
            )

        logger.info(f"✅ Deleted project {project_id}")

    async def update_section_order(
        self,
        project_id: int,
        user_id: int,
        section_order: List[str]
    ) -> Project:
        """
        Update section order in resume JSON.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)
            section_order: New section order

        Returns:
            Updated project

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        # Update section order using repository
        project = await self.project_repo.update_section_order(project_id, section_order)

        logger.info(f"✅ Updated section order for project {project_id}")
        return project

    async def restore_version(
        self,
        project_id: int,
        user_id: int,
        section_name: str,
        version_number: int
    ) -> Project:
        """
        Restore a specific version of a section.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)
            section_name: Section to restore
            version_number: Version to restore

        Returns:
            Updated project

        Raises:
            HTTPException: If project not found, user doesn't own it, or version not found
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        try:
            # Restore version using VersionService
            result = VersionService.restore_version(
                project, section_name, version_number, self.db
            )

            # Update the resume_json with restored data
            if project.resume_json and section_name in project.resume_json:
                project.resume_json[section_name] = result["data"]

                from sqlalchemy.orm.attributes import flag_modified
                flag_modified(project, 'resume_json')

                project.updated_at = datetime.utcnow()
                self.db.commit()
                self.db.refresh(project)

            logger.info(f"✅ Restored version {version_number} of {section_name} for project {project_id}")
            return project

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    async def clear_version_history(self, project_id: int, user_id: int) -> Project:
        """
        Clear all version history for a project.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)

        Returns:
            Updated project

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        # Clear history using VersionService
        VersionService.clear_version_history(project, self.db)

        # Refresh project
        self.db.refresh(project)

        logger.info(f"✅ Cleared version history for project {project_id}")
        return project

    async def compile_resume(self, project_id: int, user_id: int) -> dict:
        """
        Manually trigger PDF compilation for a project.
        Runs in background and returns immediately.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)

        Returns:
            Status dictionary

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        if not project.resume_json:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Project resume_json is empty"
            )

        # Check cache first
        from services.pdf_cache_service import calculate_resume_hash, is_cache_valid
        current_hash = calculate_resume_hash(project.resume_json)

        if is_cache_valid(project, current_hash):
            logger.info(f"✓ Cache already valid for project {project_id}")
            return {
                "message": "PDF already compiled (cached)",
                "project_id": project_id,
                "status": "ready",
                "cached": True
            }

        # Trigger background compilation using pdf_cache_service
        import asyncio
        from config.database import SessionLocal

        async def run_background_generation():
            from services.pdf_cache_service import generate_pdf_background
            db_session = SessionLocal()
            try:
                await generate_pdf_background(project_id, user_id, db_session)
            finally:
                db_session.close()

        asyncio.create_task(run_background_generation())

        logger.info(f"🚀 Started background compilation for project {project_id}")

        return {
            "message": "Resume compilation started in background",
            "project_id": project_id,
            "status": "compiling"
        }

    async def get_pdf_status(self, project_id: int, user_id: int) -> dict:
        """
        Check PDF generation status for a project.

        Args:
            project_id: Project ID
            user_id: User ID (for ownership check)

        Returns:
            Status dictionary with cache info

        Raises:
            HTTPException: If project not found or user doesn't own it
        """
        # Get and verify ownership
        project = await self.get_project(project_id, user_id)

        if not project.resume_json:
            return {
                "project_id": project_id,
                "pdf_cached": False,
                "needs_regeneration": True,
                "error": "Resume JSON is empty"
            }

        # Check cache validity
        from services.pdf_cache_service import calculate_resume_hash, is_cache_valid
        current_hash = calculate_resume_hash(project.resume_json)

        status_dict = {
            "project_id": project_id,
            "pdf_cached": is_cache_valid(project, current_hash),
            "needs_regeneration": not is_cache_valid(project, current_hash)
        }

        logger.info(f"📊 PDF status for project {project_id}: {status_dict}")
        return status_dict
