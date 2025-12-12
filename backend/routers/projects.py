from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from fastapi.responses import FileResponse, StreamingResponse, Response
from sqlalchemy.orm import Session
import asyncio
import json
import re
import tempfile
import os
import logging
from datetime import datetime, timezone

from config.database import get_db
from config.settings import settings
from schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate, ProjectList, SectionOrderUpdate
from middleware.auth_middleware import get_current_user, get_current_verified_user
from models.user import User
from models.project import Project
from models.base_resume import BaseResume
from services.project_service import ProjectService
from services.version_service import VersionService
from services.pdf_service import PDFService
from services.docx import generate_resume_from_json, get_default_section_order
from services.resume_agent_service import tailor_resume_with_agent, edit_resume_with_instructions
from services.conversational_agent_service import ConversationalAgentService
from services.docx_to_pdf_service import convert_docx_to_pdf
from services.pdf_cache_service import (
    calculate_resume_hash,
    is_cache_valid,
    generate_pdf_background,
    get_cached_pdf
)
from schemas.resume import ResumeTailorRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=List[ProjectList])
async def get_all_projects(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get all projects for current user"""
    project_service = ProjectService(db)
    projects = await project_service.list_projects(current_user.id)
    return projects


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Create a new project"""
    project_service = ProjectService(db)
    project = await project_service.create_project(current_user.id, project_data)
    return project


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get a specific project"""
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_update: ProjectUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Update a project"""
    project_service = ProjectService(db)
    project = await project_service.update_project(project_id, current_user.id, project_update)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Delete a project"""
    project_service = ProjectService(db)
    await project_service.delete_project(project_id, current_user.id)
    return None


@router.get("/{project_id}/pdf")
async def download_project_pdf(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Download PDF preview for a project with smart caching
    """
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)

    if not project.original_docx or not project.resume_json:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume data not found for this project"
        )

    try:
        # Generate PDF using PDFService (with caching)
        pdf_bytes, media_type = await PDFService.get_or_generate_pdf(project)

        # Determine file extension
        is_pdf = media_type == "application/pdf"
        file_ext = "pdf" if is_pdf else "docx"

        return Response(
            content=pdf_bytes,
            media_type=media_type,
            headers={
                "Content-Disposition": f'inline; filename="{project.project_name.replace(" ", "_")}_preview.{file_ext}"',
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )

    except Exception as e:
        logger.error(f"Failed to generate PDF for project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF: {str(e)}"
        )


@router.get("/{project_id}/docx")
async def download_project_docx(
    project_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Generate and download DOCX for a project"""
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)

    if not project.original_docx or not project.resume_json:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume data not found for this project"
        )

    try:
        # Generate DOCX using PDFService
        docx_bytes = await PDFService.generate_resume_docx_async(project)

        # Save to temporary file for download
        with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp:
            tmp.write(docx_bytes)
            tmp_path = tmp.name

        # Schedule cleanup of temp file after response is sent
        background_tasks.add_task(os.unlink, tmp_path)

        # Return file
        filename = f"{project.project_name.replace(' ', '_')}.docx"
        return FileResponse(
            tmp_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=filename
        )

    except Exception as e:
        logger.error(f"Failed to generate DOCX for project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate DOCX: {str(e)}"
        )


@router.post("/{project_id}/tailor-with-agent")
async def tailor_project_resume_with_agent(
    project_id: int,
    request: ResumeTailorRequest,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Tailor project resume using LangChain Agent with streaming updates

    This endpoint uses a ReAct agent with:
    1. Guardrail to validate intent (job description or resume modification)
    2. Job summarization tool to extract requirements
    3. Resume tailoring tool to apply changes
    4. Streaming responses after each tool execution

    Process Flow:
    - User clicks "Tailor Resume" with job description
    - Agent validates intent (guardrail)
    - If valid: Agent summarizes job → tailors resume
    - Updates sent after each step
    - Final tailored JSON returned and saved to database

    Returns:
        StreamingResponse with Server-Sent Events (SSE) format
        Each event contains JSON with status updates
    """
    # Check user has sufficient credits
    if current_user.credits < settings.MINIMUM_CREDITS_FOR_TAILOR:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient credits. You have {current_user.credits} credits. Minimum {settings.MINIMUM_CREDITS_FOR_TAILOR} credits required to tailor resume."
        )

    # Validate project exists
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    if not project.resume_json:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume JSON not found for this project"
        )

    async def event_generator():
        """Generate Server-Sent Events for streaming"""
        try:
            # Stream from the agent
            final_result = None
            tailored_json_for_pdf = None  # Store tailored JSON for immediate PDF generation

            async for update in tailor_resume_with_agent(
                resume_json=project.resume_json,
                job_description=request.job_description,
                project_id=project_id
            ):
                # Send update as SSE
                event_data = json.dumps(update)
                yield f"data: {event_data}\n\n"

                # OPTIMIZATION: Generate PDF immediately when resume is ready
                # Handle BOTH tailoring (resume_complete) AND modification (final)
                should_generate_pdf = False

                if update.get("type") == "resume_complete" and update.get("tailored_json"):
                    # Job description tailoring completed
                    tailored_json_for_pdf = update.get("tailored_json")
                    should_generate_pdf = True
                    logger.info(f"Resume tailoring completed - preparing PDF generation")
                elif update.get("type") == "final" and update.get("success") and update.get("tailored_json"):
                    # Resume modification completed (modification uses 'final' event)
                    tailored_json_for_pdf = update.get("tailored_json")
                    should_generate_pdf = True
                    logger.info(f"Resume modification completed - preparing PDF generation")

                if should_generate_pdf:
                    try:
                        logger.info(f"Generating PDF immediately from tailored JSON for project {project_id}")

                        # Step 1: Generate DOCX from tailored JSON
                        docx_bytes = generate_resume_from_json(
                            resume_json=tailored_json_for_pdf,
                            base_resume_docx=project.original_docx,
                            section_order=tailored_json_for_pdf.get('section_order')
                        )

                        # Step 2: Convert DOCX to PDF
                        pdf_bytes, _ = convert_docx_to_pdf(docx_bytes)

                        # Step 3: Encode PDF as base64 for transmission
                        import base64
                        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')

                        logger.info(f"✓ PDF generated successfully for project {project_id}")

                        # Send pdf_ready event with PDF data
                        pdf_ready_event = json.dumps({
                            "type": "pdf_ready",
                            "message": "PDF generated successfully!",
                            "pdf_data": pdf_base64
                        })
                        yield f"data: {pdf_ready_event}\n\n"

                    except Exception as pdf_error:
                        logger.error(f"PDF generation failed: {pdf_error}")
                        error_event = json.dumps({
                            "type": "pdf_error",
                            "message": f"PDF generation failed: {str(pdf_error)}"
                        })
                        yield f"data: {error_event}\n\n"

                # Store final result
                if update.get("type") == "final":
                    final_result = update

            # Update database if tailoring succeeded
            if final_result and final_result.get("success") and final_result.get("tailored_json"):
                logger.info(f"Saving tailored resume to database for project {project_id}")
                logger.info(f"Final result keys: {list(final_result.keys())}")
                logger.info(f"Has cover_letter: {bool(final_result.get('cover_letter'))}")
                logger.info(f"Has email_body: {bool(final_result.get('email_body'))}")

                # Create a new database session for saving
                # (The original session might be detached after streaming)
                from config.database import SessionLocal
                from models import CreditTransaction, TransactionType
                from math import ceil
                db_new = SessionLocal()
                try:
                    # Fetch the project fresh from the database
                    project_to_update = db_new.query(Project).filter(
                        Project.id == project_id,
                        Project.user_id == current_user.id
                    ).first()

                    if project_to_update:
                        # Save versions using VersionService for changed sections
                        new_resume_json = final_result["tailored_json"]

                        for section_name in VersionService.VERSIONED_SECTIONS:
                            if section_name in new_resume_json:
                                try:
                                    VersionService.create_version(
                                        project_to_update,
                                        section_name,
                                        new_resume_json[section_name],
                                        db_new
                                    )
                                except Exception as e:
                                    logger.warning(f"Failed to create version for {section_name}: {e}")

                        # OLD SYSTEM: Also save to tailoring_history for backward compatibility
                        history_entry = {
                            "timestamp": datetime.utcnow().isoformat(),
                            "resume_json": current_resume_json,
                            "job_description": request.job_description,
                            "changes_made": final_result.get("changes_made", [])
                        }

                        if project_to_update.tailoring_history is None:
                            project_to_update.tailoring_history = []

                        project_to_update.tailoring_history.insert(0, history_entry)
                        if len(project_to_update.tailoring_history) > 10:
                            project_to_update.tailoring_history = project_to_update.tailoring_history[:10]

                        flag_modified(project_to_update, "tailoring_history")

                        # Save to message_history for chat interface
                        message_entry = {
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "text": request.job_description,
                            "type": "job_description"  # Will be detected as job_description or edit by intent
                        }

                        # Initialize message_history if it doesn't exist
                        if project_to_update.message_history is None:
                            project_to_update.message_history = []

                        # Add to message_history (keep last 50 messages)
                        project_to_update.message_history.insert(0, message_entry)
                        if len(project_to_update.message_history) > 50:
                            project_to_update.message_history = project_to_update.message_history[:50]

                        # Mark message_history as modified for SQLAlchemy
                        from sqlalchemy.orm.attributes import flag_modified
                        flag_modified(project_to_update, "message_history")

                        # Update with new tailored resume
                        project_to_update.resume_json = final_result["tailored_json"]
                        flag_modified(project_to_update, "resume_json")

                        # Save the job description that was used for this tailoring
                        project_to_update.last_tailoring_jd = request.job_description
                        logger.info(f"✓ Saved last tailoring JD for project {project_id}")

                        # Save cover letter if generated
                        cover_letter_text = final_result.get("cover_letter", "")
                        if cover_letter_text:
                            project_to_update.cover_letter_text = cover_letter_text
                            project_to_update.cover_letter_generated_at = datetime.utcnow()
                            logger.info(f"✓ Cover letter saved for project {project_id} (length: {len(cover_letter_text)} chars)")
                        else:
                            logger.warning(f"⚠ Cover letter is empty for project {project_id}, not saving")

                        # Save email if generated (with subject and body)
                        email_subject = final_result.get("email_subject", "")
                        email_body_text = final_result.get("email_body", "")
                        if email_body_text:
                            # Store subject and body together with clear separator
                            # Format: SUBJECT_LINE:\n[subject]\n\nEMAIL_BODY:\n[body]
                            full_email = f"SUBJECT_LINE:\n{email_subject}\n\nEMAIL_BODY:\n{email_body_text}" if email_subject else email_body_text
                            project_to_update.email_body_text = full_email
                            project_to_update.email_generated_at = datetime.utcnow()
                            logger.info(f"✓ Email saved for project {project_id} with subject: {email_subject}")
                        else:
                            logger.warning(f"⚠ Email body is empty for project {project_id}, not saving")

                        # Deduct credits based on actual token usage
                        token_usage = final_result.get("token_usage", {})
                        total_tokens = token_usage.get("total_tokens", 0)
                        prompt_tokens = token_usage.get("prompt_tokens", 0)
                        completion_tokens = token_usage.get("completion_tokens", 0)

                        # Calculate credits based on token usage
                        raw_credits = total_tokens / settings.TOKENS_PER_CREDIT
                        credits_to_deduct = round(raw_credits / settings.CREDIT_ROUNDING) * settings.CREDIT_ROUNDING  # Round to nearest 0.5

                        logger.info(f"Tokens used: {total_tokens}, Credits to deduct: {credits_to_deduct}")

                        # Fetch user with row-level lock to prevent race conditions
                        # .with_for_update() ensures no other transaction can modify this row
                        # until we commit (prevents double-spending if two tailorings happen simultaneously)
                        user_to_update = db_new.query(User).filter(User.id == current_user.id).with_for_update().first()
                        balance_after = 0.0  # Default value

                        if not user_to_update:
                            logger.error(f"User {current_user.id} not found for credit deduction!")
                        else:
                            # Deduct credits (row is locked, safe from concurrent modifications)
                            user_to_update.credits -= credits_to_deduct
                            balance_after = user_to_update.credits

                            # Increment tailor count
                            user_to_update.tailor_count = (user_to_update.tailor_count or 0) + 1

                            # Get project name for transaction record
                            project_obj = db_new.query(Project).filter(Project.id == project_id).first()
                            project_name_for_tx = project_obj.project_name if project_obj else None

                            # Create credit transaction record
                            transaction = CreditTransaction(
                                user_id=current_user.id,
                                project_id=project_id,
                                project_name=project_name_for_tx,
                                amount=-credits_to_deduct,  # Negative for deduction
                                balance_after=balance_after,
                                transaction_type=TransactionType.TAILOR,
                                tokens_used=total_tokens,
                                prompt_tokens=prompt_tokens,
                                completion_tokens=completion_tokens,
                                description=f"Resume tailored for project {project_id}"
                            )
                            db_new.add(transaction)

                            logger.info(
                                f"✓ Credits deducted: {credits_to_deduct} (from {balance_after + credits_to_deduct} to {balance_after})"
                            )

                        db_new.commit()
                        if user_to_update:
                            db_new.refresh(user_to_update)
                        logger.info(f"✓ Successfully saved tailored resume, history, and credits for project {project_id}")

                        # Send database update confirmation with credit info
                        yield f"data: {json.dumps({'type': 'db_update', 'message': 'Resume saved to database with version history', 'credits_deducted': credits_to_deduct, 'credits_remaining': balance_after})}\n\n"
                except Exception as db_error:
                    logger.error(f"Database save failed: {db_error}")
                    db_new.rollback()
                finally:
                    db_new.close()

        except Exception as e:
            logger.error(f"Agent streaming failed for project {project_id}: {e}")
            error_event = json.dumps({
                "type": "error",
                "message": f"Streaming failed: {str(e)}"
            })
            yield f"data: {error_event}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )


@router.post("/{project_id}/edit-resume")
async def edit_project_resume(
    project_id: int,
    request: ResumeTailorRequest,  # Reusing same request schema
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Edit project resume based on user instructions (no cover letter/email generation)

    This endpoint is used when the user wants to make specific edits to their resume
    without generating cover letter or email. It's triggered when the intent validator
    identifies "resume_modification" intent.

    Process Flow:
    - User provides edit instructions (e.g., "Add Python to skills section")
    - Agent validates intent
    - If valid: Agent applies edits to specific resume sections
    - Returns edited JSON and saves to database
    - Skips cover letter and email generation

    Returns:
        StreamingResponse with Server-Sent Events (SSE) format
        Each event contains JSON with status updates
    """
    # Check user has sufficient credits (editing costs less than tailoring)
    if current_user.credits < settings.MINIMUM_CREDITS_FOR_TAILOR:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient credits. You have {current_user.credits} credits. Minimum {settings.MINIMUM_CREDITS_FOR_TAILOR} credits required."
        )

    # Validate project exists
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    if not project.resume_json:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume JSON not found for this project"
        )

    async def event_generator():
        """Generate Server-Sent Events for streaming"""
        try:
            # Stream from the editing agent
            final_result = None
            edited_json_for_pdf = None  # Store edited JSON for immediate PDF generation

            async for update in edit_resume_with_instructions(
                resume_json=project.resume_json,
                edit_instructions=request.job_description,  # Reusing field name
                project_id=project_id
            ):
                # Send update as SSE
                event_data = json.dumps(update)
                yield f"data: {event_data}\n\n"

                # OPTIMIZATION: Generate PDF immediately when resume modification is complete
                # Check for 'final' event with 'tailored_json' (resume modification returns this)
                if update.get("type") == "final" and update.get("success") and update.get("tailored_json"):
                    edited_json_for_pdf = update.get("tailored_json")

                    try:
                        logger.info(f"Generating PDF immediately from edited JSON for project {project_id}")

                        # Step 1: Generate DOCX from edited JSON
                        docx_bytes = generate_resume_from_json(
                            resume_json=edited_json_for_pdf,
                            base_resume_docx=project.original_docx,
                            section_order=edited_json_for_pdf.get('section_order')
                        )

                        # Step 2: Convert DOCX to PDF
                        pdf_bytes, _ = convert_docx_to_pdf(docx_bytes)

                        # Step 3: Encode PDF as base64 for transmission
                        import base64
                        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')

                        logger.info(f"✓ PDF generated successfully for edited resume (project {project_id})")

                        # Send pdf_ready event with PDF data
                        pdf_ready_event = json.dumps({
                            "type": "pdf_ready",
                            "message": "PDF generated successfully!",
                            "pdf_data": pdf_base64
                        })
                        yield f"data: {pdf_ready_event}\n\n"

                    except Exception as pdf_error:
                        logger.error(f"PDF generation failed for edited resume: {pdf_error}")
                        error_event = json.dumps({
                            "type": "pdf_error",
                            "message": f"PDF generation failed: {str(pdf_error)}"
                        })
                        yield f"data: {error_event}\n\n"

                # Store final result
                if update.get("type") == "final":
                    final_result = update

            # Update database if editing succeeded
            if final_result and final_result.get("success") and final_result.get("edited_json"):
                logger.info(f"Saving edited resume to database for project {project_id}")

                # Create a new database session for saving
                from config.database import SessionLocal
                from models import CreditTransaction, TransactionType
                db_new = SessionLocal()
                try:
                    # Fetch the project fresh from the database
                    project_to_update = db_new.query(Project).filter(
                        Project.id == project_id,
                        Project.user_id == current_user.id
                    ).first()

                    if project_to_update:
                        # Save versions using VersionService for changed sections
                        new_resume_json = final_result["edited_json"]

                        for section_name in VersionService.VERSIONED_SECTIONS:
                            if section_name in new_resume_json:
                                try:
                                    VersionService.create_version(
                                        project_to_update,
                                        section_name,
                                        new_resume_json[section_name],
                                        db_new
                                    )
                                except Exception as e:
                                    logger.warning(f"Failed to create version for {section_name}: {e}")

                        # OLD SYSTEM: Also save to tailoring_history for backward compatibility
                        history_entry = {
                            "timestamp": datetime.utcnow().isoformat(),
                            "resume_json": current_resume_json,
                            "edit_instructions": request.job_description,
                            "changes_made": final_result.get("sections_modified", []),
                            "changes_description": final_result.get("changes_description", "")
                        }

                        # Initialize history if it doesn't exist
                        if project_to_update.tailoring_history is None:
                            project_to_update.tailoring_history = []

                        # Add to history (keep last 10 versions)
                        project_to_update.tailoring_history.insert(0, history_entry)
                        if len(project_to_update.tailoring_history) > 10:
                            project_to_update.tailoring_history = project_to_update.tailoring_history[:10]

                        flag_modified(project_to_update, "tailoring_history")

                        # Update with edited resume
                        project_to_update.resume_json = new_resume_json

                        # Don't update cover letter or email (editing only)

                        # Deduct credits based on actual token usage
                        token_usage = final_result.get("token_usage", {})
                        total_tokens = token_usage.get("total_tokens", 0)
                        prompt_tokens = token_usage.get("prompt_tokens", 0)
                        completion_tokens = token_usage.get("completion_tokens", 0)

                        # Calculate credits based on token usage
                        raw_credits = total_tokens / settings.TOKENS_PER_CREDIT
                        credits_to_deduct = round(raw_credits / settings.CREDIT_ROUNDING) * settings.CREDIT_ROUNDING

                        logger.info(f"Tokens used: {total_tokens}, Credits to deduct: {credits_to_deduct}")

                        # Fetch user with row-level lock
                        user_to_update = db_new.query(User).filter(User.id == current_user.id).with_for_update().first()
                        balance_after = 0.0

                        if not user_to_update:
                            logger.error(f"User {current_user.id} not found for credit deduction!")
                        else:
                            # Deduct credits
                            user_to_update.credits -= credits_to_deduct
                            balance_after = user_to_update.credits

                            # Increment tailor count
                            user_to_update.tailor_count = (user_to_update.tailor_count or 0) + 1

                            # Get project name for transaction record
                            project_obj = db_new.query(Project).filter(Project.id == project_id).first()
                            project_name_for_tx = project_obj.project_name if project_obj else None

                            # Create credit transaction record
                            transaction = CreditTransaction(
                                user_id=current_user.id,
                                project_id=project_id,
                                project_name=project_name_for_tx,
                                amount=-credits_to_deduct,
                                balance_after=balance_after,
                                transaction_type=TransactionType.TAILOR,  # Using same type
                                tokens_used=total_tokens,
                                prompt_tokens=prompt_tokens,
                                completion_tokens=completion_tokens,
                                description=f"Resume edited for project {project_id}"
                            )
                            db_new.add(transaction)

                            logger.info(f"✓ Credits deducted: {credits_to_deduct}")

                        db_new.commit()
                        if user_to_update:
                            db_new.refresh(user_to_update)
                        logger.info(f"✓ Successfully saved edited resume for project {project_id}")

                        # Send database update confirmation
                        yield f"data: {json.dumps({'type': 'db_update', 'message': 'Resume saved to database', 'credits_deducted': credits_to_deduct, 'credits_remaining': balance_after})}\n\n"
                except Exception as db_error:
                    logger.error(f"Database save failed: {db_error}")
                    db_new.rollback()
                finally:
                    db_new.close()

        except Exception as e:
            logger.error(f"Editing streaming failed for project {project_id}: {e}")
            error_event = json.dumps({
                "type": "error",
                "message": f"Editing failed: {str(e)}"
            })
            yield f"data: {error_event}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


@router.put("/{project_id}/section-order", response_model=ProjectResponse)
async def update_section_order(
    project_id: int,
    order_update: SectionOrderUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Update section order for a project"""
    project_service = ProjectService(db)
    project = await project_service.update_section_order(
        project_id, current_user.id, order_update.section_order
    )
    return project


@router.post("/{project_id}/restore-version", response_model=ProjectResponse)
async def restore_version(
    project_id: int,
    section_name: str,
    version_number: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Restore a previous version for a specific section"""
    project_service = ProjectService(db)
    project = await project_service.restore_version(
        project_id, current_user.id, section_name, version_number
    )
    return project


@router.post("/{project_id}/clear-version-history", response_model=ProjectResponse)
async def clear_version_history(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Clear all version history for a project"""
    project_service = ProjectService(db)
    project = await project_service.clear_version_history(project_id, current_user.id)
    return project


@router.get("/{project_id}/cover-letter")
async def get_cover_letter(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get cover letter text for a project"""
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)

    if not project.cover_letter_text:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cover letter not generated yet. Please tailor the resume first."
        )

    return {
        "success": True,
        "cover_letter": project.cover_letter_text,
        "generated_at": project.cover_letter_generated_at.isoformat() if project.cover_letter_generated_at else None
    }


@router.get("/{project_id}/cover-letter/docx")
async def download_cover_letter_docx(
    project_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Download cover letter as DOCX"""
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)

    if not project.cover_letter_text:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cover letter not generated yet. Please tailor the resume first."
        )

    try:
        # Generate DOCX using PDFService
        docx_bytes = await PDFService.generate_cover_letter_docx_async(project)

        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp:
            tmp.write(docx_bytes)
            tmp_path = tmp.name

        # Schedule cleanup
        background_tasks.add_task(os.unlink, tmp_path)

        # Return file
        filename = f"{project.project_name.replace(' ', '_')}_cover_letter.docx"
        return FileResponse(
            tmp_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=filename
        )

    except Exception as e:
        logger.error(f"Failed to generate cover letter DOCX: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate cover letter: {str(e)}"
        )


@router.get("/{project_id}/cover-letter/pdf")
async def download_cover_letter_pdf(
    project_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Download cover letter as PDF"""
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)

    if not project.cover_letter_text:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cover letter not generated yet. Please tailor the resume first."
        )

    try:
        # Generate PDF using PDFService
        pdf_bytes = await PDFService.generate_cover_letter_pdf_async(project)

        # Return the file directly
        filename = f"{project.project_name.replace(' ', '_')}_cover_letter.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            }
        )

    except Exception as e:
        logger.error(f"Failed to generate cover letter PDF: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate cover letter PDF: {str(e)}"
        )


@router.get("/{project_id}/email")
async def get_email_body(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Get recruiter email for a project"""
    project_service = ProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)

    if not project.email_body_text:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email not generated yet. Please tailor the resume first."
        )

    # Extract subject from email body
    email_body = project.email_body_text
    subject = "Application"  # Default subject (fallback only)
    body = email_body

    # Try new format first: SUBJECT_LINE: and EMAIL_BODY:
    if email_body and "SUBJECT_LINE:" in email_body and "EMAIL_BODY:" in email_body:
        try:
            parts = email_body.split("EMAIL_BODY:", 1)
            if len(parts) == 2:
                # Extract subject
                subject_part = parts[0].strip()
                subject = subject_part.replace("SUBJECT_LINE:", "").strip()
                # Extract body
                body = parts[1].strip()
        except Exception as e:
            logger.warning(f"Failed to parse new email format: {e}")
    elif email_body and ("Subject:" in email_body[:100]):
        # Fallback to old format
        parts = email_body.split('\n\n', 1)
        if len(parts) >= 2 and "Subject:" in parts[0]:
            subject = parts[0].replace("Subject:", "").strip()
            body = parts[1].strip()
        else:
            lines = email_body.split('\n', 1)
            if len(lines) == 2 and "Subject:" in lines[0]:
                subject = lines[0].replace("Subject:", "").strip()
                body = lines[1].strip()

    return {
        "success": True,
        "email_subject": subject,
        "email_body": body,
        "generated_at": project.email_generated_at.isoformat() if project.email_generated_at else None
    }


# ============================================================================
# PDF CACHING AND GENERATION ENDPOINTS
# ============================================================================

@router.post("/{project_id}/compile", status_code=status.HTTP_200_OK)
async def compile_resume(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Manually trigger PDF compilation for a project"""
    project_service = ProjectService(db)
    result = await project_service.compile_resume(project_id, current_user.id)
    return result


@router.get("/{project_id}/pdf-status", status_code=status.HTTP_200_OK)
async def get_pdf_generation_status(
    project_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Check PDF generation status"""
    project_service = ProjectService(db)
    status_dict = await project_service.get_pdf_status(project_id, current_user.id)
    return status_dict


# ============================================================================
# DIRECT TAILORING ENDPOINT - SIMPLE VERSION
# ============================================================================

class TailorDirectRequest(BaseModel):
    visual_proposal: str  # Contains all changes!
    resume_json: Dict[str, Any]  # What to apply changes to

class TailorDirectResponse(BaseModel):
    success: bool
    tailored_json: Dict[str, Any]
    message: str

@router.post("/{project_id}/tailor-direct", response_model=TailorDirectResponse)
async def tailor_resume_direct(
    project_id: int,
    request: TailorDirectRequest,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    SIMPLE tailoring endpoint - no streaming!

    Flow:
    1. Receive proposal + resume JSON
    2. Call LLM to apply changes
    3. Return enhanced JSON IMMEDIATELY
    4. Update database in background

    Returns enhanced JSON instantly, user sees changes right away!
    """
    import time
    start_time = time.time()

    # Validate project exists and belongs to user
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    try:
        from langchain_openai import ChatOpenAI
        from langchain.prompts import ChatPromptTemplate

        logger.info(f"[TailorDirect] ⏱️ START - Project {project_id}")

        # Create LLM instance
        llm = ChatOpenAI(
            model="gpt-4-turbo",
            temperature=0.7,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=False
        )

        # Simple, clear prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a precise resume enhancement system.

Your ONLY job:
1. Read the proposed changes from the visual proposal
2. Apply EVERY change to the resume JSON exactly as described
3. Return the enhanced resume in the EXACT SAME JSON structure

RULES:
- Make ONLY the changes listed in the proposal
- Do NOT add anything not mentioned in the proposal
- Do NOT skip any proposed changes
- Maintain exact JSON structure (all fields, all sections)
- Return ONLY valid JSON, no markdown, no explanations"""),
            ("user", """PROPOSED CHANGES TO APPLY:
{visual_proposal}

CURRENT RESUME JSON:
{resume_json}

Apply ALL the proposed changes above and return the enhanced resume JSON:""")
        ])

        # Call LLM (the slow part)
        logger.info(f"[TailorDirect] 🤖 Calling GPT-4-turbo...")
        chain = prompt | llm
        result = await chain.ainvoke({
            "visual_proposal": request.visual_proposal,
            "resume_json": json.dumps(request.resume_json, indent=2)
        })

        elapsed = time.time() - start_time
        logger.info(f"[TailorDirect] ⚠️ GPT-4-turbo call took {elapsed:.2f}s")

        # Parse result
        content = result.content.strip()
        if content.startswith("```json"):
            content = content.split("```json")[1].split("```")[0].strip()
        elif content.startswith("```"):
            content = content.split("```")[1].split("```")[0].strip()

        enhanced_json = json.loads(content)

        # Update DB immediately (fast! ~0.1s)
        project.resume_json = enhanced_json
        project.updated_at = datetime.now(timezone.utc)
        db.commit()

        total_time = time.time() - start_time
        logger.info(f"[TailorDirect] ✅ Complete in {total_time:.2f}s - DB updated, OnlyOffice will reload")

        # Return result
        return TailorDirectResponse(
            success=True,
            tailored_json=enhanced_json,
            message="Resume tailored successfully"
        )

    except Exception as e:
        logger.error(f"[TailorDirect] ❌ Tailoring failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to tailor resume: {str(e)}"
        )


# ============================================================================
# WEBSOCKET ENDPOINT FOR REAL-TIME UPDATES
# ============================================================================
# NOTE: WebSocket endpoint moved to main.py due to routing conflicts
# See main.py @app.websocket("/api/projects/ws")
