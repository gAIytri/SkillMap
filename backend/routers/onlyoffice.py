"""
PHASE 3: OnlyOffice Integration Router
Handles document editing configuration and callbacks

This is a NEW file - does not modify existing functionality.
Can be disabled by setting USE_ONLYOFFICE=false in .env
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import logging
import hashlib
import json
import hmac
import time
import asyncio
from typing import Dict, Any
from io import BytesIO

from config.database import get_db
from config.settings import Settings
from middleware.auth_middleware import get_current_verified_user
from models.user import User
from repositories.factory import RepositoryFactory
from services.pdf_service import PDFService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/onlyoffice", tags=["OnlyOffice"])

# Initialize settings
settings = Settings()


def generate_signed_token(project_id: int, user_id: int, document_type: str = "resume", expires_in: int = 3600) -> str:
    """Generate a signed token for secure document access"""
    timestamp = int(time.time()) + expires_in
    data = f"{project_id}:{user_id}:{document_type}:{timestamp}"
    signature = hmac.new(
        settings.SECRET_KEY.encode(),
        data.encode(),
        hashlib.sha256
    ).hexdigest()
    return f"{data}:{signature}"


def verify_signed_token(token: str) -> tuple[int, int, str] | None:
    """Verify and extract project_id, user_id, and document_type from signed token"""
    try:
        parts = token.split(":")
        if len(parts) != 5:
            return None

        project_id, user_id, document_type, timestamp, signature = parts

        # Check expiration
        if int(timestamp) < int(time.time()):
            logger.warning("Token expired")
            return None

        # Verify signature
        data = f"{project_id}:{user_id}:{document_type}:{timestamp}"
        expected_signature = hmac.new(
            settings.SECRET_KEY.encode(),
            data.encode(),
            hashlib.sha256
        ).hexdigest()

        if signature != expected_signature:
            logger.warning("Invalid token signature")
            return None

        return int(project_id), int(user_id), document_type
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        return None


@router.get("/document/{token}")
async def get_document_with_token(
    token: str,
    db: Session = Depends(get_db)
) -> StreamingResponse:
    """
    Public endpoint for OnlyOffice to download DOCX using signed token.

    This endpoint does NOT require JWT authentication. Instead, it uses
    HMAC-signed tokens for security. OnlyOffice Document Server calls this
    endpoint to download the DOCX file for editing.

    Args:
        token: Signed token containing project_id, user_id, timestamp, and signature
        db: Database session

    Returns:
        StreamingResponse with DOCX file

    Raises:
        HTTPException: If token is invalid/expired or project not found
    """
    # Verify the signed token
    result = verify_signed_token(token)
    if not result:
        logger.warning(f"Invalid token attempt: {token[:20]}...")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    project_id, user_id, document_type = result
    logger.info(f"Valid token for project {project_id}, user {user_id}, type {document_type}")

    # Get project from database
    project_repo = RepositoryFactory.get_project_repository(db)
    project = await project_repo.get_by_id(project_id)

    # Verify project exists and belongs to the user from token
    if not project or project.user_id != user_id:
        logger.warning(f"Project {project_id} not found or access denied for user {user_id}")
        raise HTTPException(status_code=404, detail="Project not found")

    # Generate DOCX based on document type
    logger.info(f"Generating {document_type} DOCX for project {project_id} via signed token")
    try:
        # Determine filename based on document type
        if document_type == "cover_letter":
            filename = f"{project.project_name}_cover_letter.docx"
        elif document_type == "email":
            filename = f"{project.project_name}_email.docx"
        else:  # resume
            filename = f"{project.project_name}.docx"

        # Generate appropriate DOCX based on type
        if document_type == "resume":
            # Generate resume DOCX from resume_json
            docx_bytes = await PDFService.generate_resume_docx_async(project)

        elif document_type == "cover_letter":
            # Generate cover letter DOCX from cover_letter_text
            if project.cover_letter_text:
                docx_bytes = await PDFService.generate_cover_letter_docx_async(project)
            else:
                # Generate empty template using simple DOCX generation
                from docx import Document
                import asyncio
                def create_empty_cover_letter():
                    doc = Document()
                    doc.add_heading('Cover Letter', 0)
                    doc.add_paragraph('Your cover letter will appear here.')
                    doc.add_paragraph('')
                    doc.add_paragraph('Start editing to add content.')
                    from io import BytesIO
                    docx_file = BytesIO()
                    doc.save(docx_file)
                    return docx_file.getvalue()
                docx_bytes = await asyncio.to_thread(create_empty_cover_letter)

        elif document_type == "email":
            # Generate email DOCX from email_body_text
            from docx import Document
            import asyncio
            def create_email_docx():
                doc = Document()
                if project.email_body_text:
                    doc.add_heading('Recruiter Email', 0)
                    # Add email content
                    for paragraph in project.email_body_text.split('\n'):
                        if paragraph.strip():
                            doc.add_paragraph(paragraph)
                else:
                    doc.add_heading('Recruiter Email', 0)
                    doc.add_paragraph('Your recruiter email will appear here.')
                    doc.add_paragraph('')
                    doc.add_paragraph('Start editing to add content.')
                from io import BytesIO
                docx_file = BytesIO()
                doc.save(docx_file)
                return docx_file.getvalue()
            docx_bytes = await asyncio.to_thread(create_email_docx)
        else:
            raise HTTPException(status_code=400, detail=f"Invalid document type: {document_type}")

        logger.info(f"✅ Generated {document_type} DOCX for project {project_id} ({len(docx_bytes)} bytes)")

        # Return DOCX as streaming response
        return StreamingResponse(
            BytesIO(docx_bytes),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f"inline; filename={filename}",
                "Cache-Control": "no-cache"
            }
        )
    except Exception as e:
        logger.error(f"Failed to generate {document_type} DOCX for project {project_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate {document_type} document")


@router.get("/config/{project_id}")
async def get_onlyoffice_config(
    project_id: int,
    document_type: str = "resume",  # NEW: document type parameter
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Generate OnlyOffice editor configuration for a project.

    Returns config object that frontend passes to OnlyOffice editor.
    This enables inline DOCX editing with auto-save.

    Args:
        project_id: ID of the project to edit
        user: Current authenticated user
        db: Database session

    Returns:
        OnlyOffice configuration dictionary

    Raises:
        HTTPException: If project not found or user doesn't own it
    """
    # Get project from database
    project_repo = RepositoryFactory.get_project_repository(db)
    project = await project_repo.get_by_id(project_id)

    if not project or project.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found")

    # Generate unique document key (changes when document changes)
    # This tells OnlyOffice when to reload the document
    # Include document_type in key so switching types forces reload
    doc_key = f"project_{project_id}_{document_type}_{int(project.updated_at.timestamp())}"

    # Generate signed token for secure public DOCX access
    # OnlyOffice can't provide JWT, so we use HMAC-signed token instead
    signed_token = generate_signed_token(project_id, user.id, document_type, expires_in=7200)  # 2 hour expiry

    # OnlyOffice configuration
    # See: https://api.onlyoffice.com/editors/config/
    config = {
        "documentType": "word",  # Word document editing
        "document": {
            "fileType": "docx",
            "key": doc_key,  # Unique key for caching
            "title": f"{project.project_name}.docx",
            # USE SIGNED TOKEN URL - OnlyOffice can download without JWT
            "url": f"{settings.BACKEND_URL}/api/onlyoffice/document/{signed_token}",
            "permissions": {
                "edit": True,
                "download": True,
                "print": True,
                "review": True,
                "comment": False,  # Disable comments for now
                "fillForms": False,
                "modifyFilter": False,
                "modifyContentControl": False
            }
        },
        "editorConfig": {
            "mode": "edit",  # Edit mode (not view)
            "callbackUrl": f"{settings.BACKEND_URL}/api/onlyoffice/callback/{project_id}?document_type={document_type}",
            "user": {
                "id": str(user.id),
                "name": user.full_name or user.email
            },
            "customization": {
                "autosave": True,  # Auto-save every few seconds
                "forcesave": True,  # Force save on close
                "compactToolbar": True,  # Compact toolbar to save space
                "compactHeader": True,  # Compact header
                "toolbarNoTabs": True,  # Hide toolbar tabs for cleaner look
                "toolbarHideFileName": True,  # Hide filename (shown in sidebar)
                "hideRightMenu": True,  # Hide right sidebar by default (plugins, comments)
                "hideRulers": True,  # Hide rulers for cleaner look
                "zoom": 100,  # Default zoom level
                "feedback": False,  # Disable feedback button
                "about": False,  # Hide about section
                "chat": False,  # Disable chat
                "comments": False,  # Disable comments
                "help": False,  # Hide help menu
                "hideNotes": True,  # Hide notes section
                "spellcheck": True,  # Keep spellcheck enabled
                "unit": "cm",  # Use cm for measurements
                "mobileForceView": True,  # Better mobile experience
                "uiTheme": "default-light"  # Light theme
            },
            "embedded": {
                "embedUrl": "",  # No embed URL
                "fullscreenUrl": "",  # No fullscreen URL
                "saveUrl": "",  # No save URL
                "shareUrl": "",  # No share URL
                "toolbarDocked": "top"  # Dock toolbar to top
            }
        }
    }

    logger.info(f"Generated OnlyOffice config for project {project_id} (user {user.id}) with signed token")
    return config


@router.post("/callback/{project_id}")
async def onlyoffice_callback(
    project_id: int,
    document_type: str = "resume",  # NEW: document type parameter
    request: Request = None,
    db: Session = Depends(get_db)
) -> Dict[str, int]:
    """
    Callback endpoint called by OnlyOffice when document is saved.
    
    OnlyOffice calls this endpoint with status updates:
    - status 1: Document being edited
    - status 2: Document ready for saving (user clicked Save)
    - status 3: Saving error
    - status 4: Document closed with no changes
    - status 6: Document being edited (force save)
    - status 7: Error during force save
    
    When status is 2 or 3, we download the edited DOCX from OnlyOffice
    and save it to our database.
    
    Args:
        project_id: ID of the project being edited
        request: FastAPI request object
        db: Database session
        
    Returns:
        {"error": 0} for success, {"error": 1} for failure
    """
    try:
        body = await request.json()
        logger.info(f"OnlyOffice callback for project {project_id}: {body}")

        status = body.get("status")

        # Status 2 or 6 means document is ready to save
        if status in [2, 6]:
            download_url = body.get("url")

            if not download_url:
                logger.error(f"No download URL in callback for project {project_id}")
                return {"error": 0}  # Return success anyway to avoid retries

            # Download the saved DOCX from OnlyOffice
            import httpx
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(download_url)
                response.raise_for_status()
                docx_bytes = response.content

            logger.info(f"Downloaded {document_type} DOCX for project {project_id} ({len(docx_bytes)} bytes)")

            # Update project with new DOCX based on document type
            project_repo = RepositoryFactory.get_project_repository(db)
            project = await project_repo.get_by_id(project_id)

            if project:
                if document_type == "resume":
                    # Save resume DOCX to original_docx field
                    await project_repo.update(project_id, {
                        "original_docx": docx_bytes
                    })
                    logger.info(f"✅ Saved resume DOCX for project {project_id}")
                    # TODO (Phase 3.2): Parse DOCX back to resume_json

                elif document_type == "cover_letter":
                    # Extract text from DOCX and save to cover_letter_text
                    from docx import Document
                    doc = Document(BytesIO(docx_bytes))
                    text_content = '\n'.join([paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()])
                    await project_repo.update(project_id, {
                        "cover_letter_text": text_content
                    })
                    logger.info(f"✅ Saved cover letter text for project {project_id}")

                elif document_type == "email":
                    # Extract text from DOCX and save to email_body_text
                    from docx import Document
                    doc = Document(BytesIO(docx_bytes))
                    text_content = '\n'.join([paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()])
                    await project_repo.update(project_id, {
                        "email_body_text": text_content
                    })
                    logger.info(f"✅ Saved email text for project {project_id}")

                # Commit the transaction
                db.commit()

        # Always return error: 0 (success) to OnlyOffice
        # This prevents OnlyOffice from retrying failed saves
        return {"error": 0}

    except Exception as e:
        logger.error(f"OnlyOffice callback error for project {project_id}: {e}", exc_info=True)
        # Return error: 1 to signal failure
        return {"error": 1}


@router.get("/health")
async def onlyoffice_health():
    """
    Health check endpoint for OnlyOffice integration.
    Verifies that OnlyOffice server is accessible.
    """
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.ONLYOFFICE_SERVER_URL}/welcome/")
            if response.status_code == 200:
                return {
                    "status": "healthy",
                    "onlyoffice_url": settings.ONLYOFFICE_SERVER_URL,
                    "enabled": settings.USE_ONLYOFFICE
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": f"OnlyOffice returned status {response.status_code}",
                    "enabled": settings.USE_ONLYOFFICE
                }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "enabled": settings.USE_ONLYOFFICE
        }
