"""
Version Service - Handles version history management for resume sections.

This service manages version control for resume sections (professional_summary,
experience, projects, skills). Only changed sections get new versions.
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
import logging

from models.project import Project

logger = logging.getLogger(__name__)


class VersionService:
    """
    Service for managing resume section version history.

    Implements selective versioning - only sections that change get new versions.
    This keeps version history lean and meaningful.
    """

    # Sections that support versioning
    VERSIONED_SECTIONS = {
        "professional_summary",
        "experience",
        "projects",
        "skills"
    }

    @staticmethod
    def initialize_version_structures(project: Project) -> None:
        """
        Initialize version_history and current_versions if not present.

        Args:
            project: Project instance to initialize
        """
        if not project.version_history:
            project.version_history = {}

        if not project.current_versions:
            project.current_versions = {}

        # Mark as modified for SQLAlchemy
        flag_modified(project, 'version_history')
        flag_modified(project, 'current_versions')

    @staticmethod
    def create_version(
        project: Project,
        section_name: str,
        new_data: Any,
        db: Session
    ) -> int:
        """
        Create a new version for a section.

        Only creates a version if the data actually changed from current version.

        Args:
            project: Project instance
            section_name: Name of section (e.g., "professional_summary")
            new_data: New section data
            db: Database session for commit

        Returns:
            New version number

        Raises:
            ValueError: If section doesn't support versioning
        """
        if section_name not in VersionService.VERSIONED_SECTIONS:
            raise ValueError(f"Section '{section_name}' does not support versioning")

        # Initialize structures if needed
        VersionService.initialize_version_structures(project)

        # Get current version number
        current_version = project.current_versions.get(section_name, 0)

        # Check if data actually changed
        if current_version > 0:
            current_data = project.version_history.get(section_name, {}).get(str(current_version))
            if current_data == new_data:
                logger.info(f"No changes detected for {section_name}, skipping version creation")
                return current_version

        # Create new version
        new_version = current_version + 1

        # Store version data
        if section_name not in project.version_history:
            project.version_history[section_name] = {}

        project.version_history[section_name][str(new_version)] = new_data
        project.current_versions[section_name] = new_version

        # Mark as modified for SQLAlchemy
        flag_modified(project, 'version_history')
        flag_modified(project, 'current_versions')

        # Update project updated_at timestamp
        project.updated_at = datetime.utcnow()

        db.commit()

        logger.info(f"✅ Created version {new_version} for {section_name} in project {project.id}")

        return new_version

    @staticmethod
    def restore_version(
        project: Project,
        section_name: str,
        version_number: int,
        db: Session
    ) -> Dict[str, Any]:
        """
        Restore a specific version of a section.
        Creates a new version from the old data (doesn't actually revert history).

        Args:
            project: Project instance
            section_name: Name of section
            version_number: Version to restore
            db: Database session

        Returns:
            Dictionary with restored version data

        Raises:
            ValueError: If section or version not found
        """
        if section_name not in VersionService.VERSIONED_SECTIONS:
            raise ValueError(f"Section '{section_name}' does not support versioning")

        if not project.version_history or section_name not in project.version_history:
            raise ValueError(f"No version history found for section '{section_name}'")

        version_str = str(version_number)
        if version_str not in project.version_history[section_name]:
            raise ValueError(f"Version {version_number} not found for section '{section_name}'")

        # Get the version data
        version_data = project.version_history[section_name][version_str]

        # Create a new version from this data
        # This preserves history (we don't delete newer versions)
        new_version = VersionService.create_version(project, section_name, version_data, db)

        logger.info(f"✅ Restored version {version_number} as new version {new_version} for {section_name}")

        return {
            "section_name": section_name,
            "restored_from_version": version_number,
            "new_version": new_version,
            "data": version_data
        }

    @staticmethod
    def clear_version_history(project: Project, db: Session) -> None:
        """
        Clear all version history for a project.
        Used when replacing the entire resume.

        Args:
            project: Project instance
            db: Database session
        """
        project.version_history = {}
        project.current_versions = {}

        # Mark as modified
        flag_modified(project, 'version_history')
        flag_modified(project, 'current_versions')

        # Update timestamp
        project.updated_at = datetime.utcnow()

        db.commit()

        logger.info(f"✅ Cleared all version history for project {project.id}")

    @staticmethod
    def get_version_history(project: Project, section_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Get version history for a project.

        Args:
            project: Project instance
            section_name: Optional - specific section to get history for

        Returns:
            Dictionary with version history
        """
        if not project.version_history:
            return {}

        if section_name:
            if section_name not in project.version_history:
                return {}
            return {
                section_name: project.version_history[section_name],
                "current_version": project.current_versions.get(section_name, 0)
            }

        # Return all history
        return {
            "version_history": project.version_history,
            "current_versions": project.current_versions
        }

    @staticmethod
    def get_version_count(project: Project, section_name: str) -> int:
        """
        Get number of versions for a section.

        Args:
            project: Project instance
            section_name: Section name

        Returns:
            Number of versions (0 if no history)
        """
        if not project.version_history or section_name not in project.version_history:
            return 0

        return len(project.version_history[section_name])

    @staticmethod
    def has_versions(project: Project, section_name: str) -> bool:
        """
        Check if a section has version history.

        Args:
            project: Project instance
            section_name: Section name

        Returns:
            True if section has versions
        """
        return VersionService.get_version_count(project, section_name) > 0

    @staticmethod
    def get_latest_version_number(project: Project, section_name: str) -> int:
        """
        Get the latest version number for a section.

        Args:
            project: Project instance
            section_name: Section name

        Returns:
            Latest version number (0 if no versions)
        """
        if not project.current_versions:
            return 0

        return project.current_versions.get(section_name, 0)

    @staticmethod
    def compare_versions(
        project: Project,
        section_name: str,
        version1: int,
        version2: int
    ) -> Dict[str, Any]:
        """
        Compare two versions of a section.

        Args:
            project: Project instance
            section_name: Section name
            version1: First version number
            version2: Second version number

        Returns:
            Dictionary with comparison results

        Raises:
            ValueError: If versions not found
        """
        if not project.version_history or section_name not in project.version_history:
            raise ValueError(f"No version history for section '{section_name}'")

        version_history = project.version_history[section_name]

        v1_str = str(version1)
        v2_str = str(version2)

        if v1_str not in version_history:
            raise ValueError(f"Version {version1} not found")

        if v2_str not in version_history:
            raise ValueError(f"Version {version2} not found")

        return {
            "section_name": section_name,
            "version1": {
                "number": version1,
                "data": version_history[v1_str]
            },
            "version2": {
                "number": version2,
                "data": version_history[v2_str]
            },
            "are_different": version_history[v1_str] != version_history[v2_str]
        }
