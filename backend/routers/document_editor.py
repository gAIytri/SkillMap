from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from config.database import get_db
from middleware.auth_middleware import get_current_verified_user
from models.user import User
from repositories.factory import RepositoryFactory
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/projects", tags=["Document Editor"])

@router.post("/{project_id}/upload-docx")
async def upload_docx(
    project_id: int,
    file: UploadFile = File(...),
    document_type: str = Form(default="resume"),
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Upload edited DOCX from Lexical editor
    Replaces OnlyOffice callback - simpler and more secure
    """
    try:
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Read DOCX bytes
        docx_bytes = await file.read()

        if not docx_bytes:
            raise HTTPException(status_code=400, detail="Empty file uploaded")

        # Save to database
        await project_repo.update(project_id, {
            "original_docx": docx_bytes
        })

        logger.info(f"✅ Saved DOCX for project {project_id} ({len(docx_bytes)} bytes) - document_type: {document_type}")

        return {
            "success": True,
            "message": "Document saved successfully",
            "size": len(docx_bytes)
        }

    except Exception as e:
        logger.error(f"❌ Failed to save DOCX for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save document: {str(e)}")
