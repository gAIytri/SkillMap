"""
PDF Service - Handles all PDF/DOCX generation and caching logic.

This service wraps document generation in async operations to avoid blocking.
"""
import asyncio
import tempfile
import os
from typing import Optional, Tuple
import logging

from models.project import Project
from services.docx import generate_resume_from_json
from services.docx_to_pdf_service import convert_docx_to_pdf
from services.pdf_cache_service import (
    calculate_resume_hash,
    is_cache_valid,
    get_cached_pdf
)

logger = logging.getLogger(__name__)


class PDFService:
    """
    Service for PDF/DOCX generation with caching and async operations.

    This service centralizes all document generation logic and makes it
    non-blocking through async/await patterns.
    """

    @staticmethod
    async def generate_resume_docx_async(project: Project) -> bytes:
        """
        Generate DOCX from project resume JSON asynchronously.

        Args:
            project: Project with resume_json data

        Returns:
            DOCX file bytes

        Raises:
            ValueError: If resume_json is invalid
        """
        if not project.resume_json:
            raise ValueError("Project resume_json is empty")

        if not project.original_docx:
            raise ValueError("Project original_docx (template) is missing")

        # Run in thread to avoid blocking
        docx_bytes = await asyncio.to_thread(
            generate_resume_from_json,
            project.resume_json,
            project.original_docx
        )

        return docx_bytes

    @staticmethod
    async def generate_resume_pdf_async(project: Project, use_cache: bool = True) -> bytes:
        """
        Generate PDF from project resume JSON asynchronously with caching.

        Args:
            project: Project with resume_json data
            use_cache: Whether to use cached PDF if available (default: True)

        Returns:
            PDF file bytes

        Raises:
            ValueError: If resume_json is invalid
        """
        # Check cache first if enabled
        if use_cache:
            cached_pdf = get_cached_pdf(project)
            if cached_pdf:
                logger.info(f"✅ Cache HIT for project {project.id}")
                return cached_pdf

            logger.info(f"📝 Cache MISS for project {project.id} - Generating new PDF")

        # Generate DOCX first
        docx_bytes = await PDFService.generate_resume_docx_async(project)

        # Convert to PDF (also run in thread)
        # convert_docx_to_pdf returns (file_bytes, media_type)
        pdf_result = await asyncio.to_thread(
            convert_docx_to_pdf,
            docx_bytes
        )
        pdf_bytes = pdf_result[0] if isinstance(pdf_result, tuple) else pdf_result

        return pdf_bytes

    @staticmethod
    async def generate_cover_letter_docx_async(project: Project) -> bytes:
        """
        Generate cover letter DOCX asynchronously.

        Args:
            project: Project with cover_letter data

        Returns:
            DOCX file bytes with cover letter

        Raises:
            ValueError: If cover_letter is missing
        """
        if not project.cover_letter_text:
            raise ValueError("Project cover_letter is empty")

        if not project.original_docx:
            raise ValueError("Project original_docx (template) is missing")

        # Create a temporary resume JSON with just the cover letter content
        # We reuse the resume template structure
        cover_letter_json = {
            "personal_info": project.resume_json.get("personal_info", {}) if project.resume_json else {},
            "cover_letter_content": project.cover_letter_text
        }

        # Generate DOCX in thread
        from services.docx import generate_cover_letter_docx
        docx_bytes = await asyncio.to_thread(
            generate_cover_letter_docx,
            project.cover_letter_text,
            project.resume_json
        )

        return docx_bytes

    @staticmethod
    async def generate_cover_letter_pdf_async(project: Project) -> bytes:
        """
        Generate cover letter PDF asynchronously.

        Args:
            project: Project with cover_letter data

        Returns:
            PDF file bytes with cover letter

        Raises:
            ValueError: If cover_letter is missing
        """
        # Generate DOCX first
        docx_bytes = await PDFService.generate_cover_letter_docx_async(project)

        # Convert to PDF in thread
        # convert_docx_to_pdf returns (file_bytes, media_type)
        pdf_result = await asyncio.to_thread(
            convert_docx_to_pdf,
            docx_bytes
        )
        pdf_bytes = pdf_result[0] if isinstance(pdf_result, tuple) else pdf_result

        return pdf_bytes

    @staticmethod
    async def compile_resume_background(project_id: int, resume_json: dict, original_docx: bytes) -> None:
        """
        Compile resume PDF in background (fire and forget).
        Used for manual compilation or after edits.

        NOTE: This method is deprecated. Use generate_pdf_background from pdf_cache_service instead.

        Args:
            project_id: Project ID
            resume_json: Resume data
            original_docx: Template DOCX bytes
        """
        logger.warning("compile_resume_background is deprecated, use pdf_cache_service.generate_pdf_background")
        try:
            # Generate DOCX
            docx_bytes = await asyncio.to_thread(
                generate_resume_from_json,
                resume_json,
                original_docx
            )

            # Generate PDF
            # convert_docx_to_pdf returns (file_bytes, media_type)
            pdf_result = await asyncio.to_thread(
                convert_docx_to_pdf,
                docx_bytes
            )
            pdf_bytes = pdf_result[0] if isinstance(pdf_result, tuple) else pdf_result

            logger.info(f"✅ Background compilation complete for project {project_id}")

        except Exception as e:
            logger.error(f"❌ Background compilation failed for project {project_id}: {e}")

    @staticmethod
    async def get_or_generate_pdf(project: Project) -> Tuple[bytes, str]:
        """
        Get cached PDF or generate new one.
        Returns tuple of (pdf_bytes, media_type).

        Args:
            project: Project instance

        Returns:
            Tuple of (PDF bytes, media type)
        """
        try:
            # generate_resume_pdf_async returns just bytes (already handles caching)
            pdf_bytes = await PDFService.generate_resume_pdf_async(project, use_cache=True)
            return pdf_bytes, "application/pdf"
        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            raise

    @staticmethod
    def get_pdf_status(project_id: int, current_hash: str) -> dict:
        """
        Check if PDF is cached and valid (synchronous check).

        Args:
            project_id: Project ID
            current_hash: Current resume JSON hash

        Returns:
            Status dictionary with cache info
        """
        # Note: This needs to be updated to work with Project objects
        # For now, return basic status
        return {
            "project_id": project_id,
            "pdf_cached": False,
            "needs_regeneration": True
        }
