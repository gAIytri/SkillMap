"""
PHASE 4: Conversational Chatbot Router

Handles conversational tailoring with match scoring and change proposals.
This is a NEW file - does not modify existing functionality.
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, List, AsyncGenerator
from pydantic import BaseModel
import logging
import json
import asyncio

from config.database import get_db
from middleware.auth_middleware import get_current_verified_user
from models.user import User
from repositories.factory import RepositoryFactory
from services.conversational_agent_service import ConversationalAgentService
from utils.cost_tracker import log_session_summary, reset_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


# Request models
class AnalyzeRequest(BaseModel):
    job_description: str


class ProposeChangesRequest(BaseModel):
    job_description: str
    analysis: Dict[str, Any]


class MessageRequest(BaseModel):
    message: str
    context: Dict[str, Any] = {}


@router.post("/projects/{project_id}/analyze")
async def analyze_job_description(
    project_id: int,
    request: AnalyzeRequest,
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Analyze job description and calculate match score.

    Step 1 of conversational flow:
    - Extract JD requirements
    - Compare with resume
    - Calculate match score (0-100)
    - Identify weak/medium/strong areas

    Args:
        project_id: Project to analyze
        job_description: Job description text
        user: Current user
        db: Database session

    Returns:
        {
            "match_score": 68,
            "jd_analysis": {
                "role": "Senior Software Engineer",
                "key_requirements": ["Python", "FastAPI", "AWS", ...],
                "required_skills": [...],
                "nice_to_have": [...]
            },
            "weak_areas": [
                {"area": "Cloud keywords", "score": 20, "details": "Missing AWS, Docker"}
            ],
            "medium_areas": [...],
            "strong_areas": [...]
        }
    """
    try:
        # Get project
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Analyze using conversational agent
        agent = ConversationalAgentService()
        analysis = await agent.analyze_job_description(
            job_description=request.job_description,
            resume_json=project.resume_json
        )

        logger.info(f"JD analyzed for project {project_id}: Match score = {analysis['match_score']}")

        return analysis

    except Exception as e:
        logger.error(f"Failed to analyze JD for project {project_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/projects/{project_id}/propose-changes")
async def propose_changes(
    project_id: int,
    request: ProposeChangesRequest,
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Propose specific changes based on analysis.

    Step 2 of conversational flow:
    - Generate change plan
    - Explain what will change and why
    - Return structured change list

    Args:
        project_id: Project to tailor
        job_description: Job description text
        analysis: Result from analyze endpoint
        user: Current user
        db: Database session

    Returns:
        {
            "proposed_changes": [
                {
                    "section": "professional_summary",
                    "change_type": "rewrite",
                    "reason": "Emphasize backend focus",
                    "impact": "+15 points"
                },
                ...
            ],
            "expected_score": 89,
            "score_improvement": 21
        }
    """
    try:
        # Get project
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Propose changes
        agent = ConversationalAgentService()
        proposals = await agent.propose_changes(
            job_description=request.job_description,
            resume_json=project.resume_json,
            analysis=request.analysis
        )

        logger.info(f"Changes proposed for project {project_id}: {len(proposals['proposed_changes'])} changes")

        return proposals

    except Exception as e:
        logger.error(f"Failed to propose changes for project {project_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Proposal failed: {str(e)}")


@router.post("/projects/{project_id}/message")
async def chat_message(
    project_id: int,
    request: MessageRequest,
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Conversational endpoint for chat messages.

    Handles various intents:
    - Initial JD paste → triggers analyze
    - Questions about analysis
    - Modification requests
    - Confirmation to proceed

    Args:
        project_id: Project context
        message: User message
        context: Chat context (previous messages, analysis, etc.)
        user: Current user
        db: Database session

    Returns:
        {
            "response": "Bot response text",
            "type": "text" | "analysis" | "proposal" | "confirmation",
            "data": {...}  # Optional structured data
        }
    """
    try:
        # Get project
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Extract resume_json while session is active
        resume_json = project.resume_json

        # Process message with agent
        agent = ConversationalAgentService()
        response = await agent.process_message(
            message=request.message,
            resume_json=resume_json,
            context=request.context
        )

        logger.info(f"Chat message processed for project {project_id}")

        return response

    except Exception as e:
        logger.error(f"Failed to process chat message for project {project_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


@router.post("/projects/{project_id}/stream")
async def stream_chat_message(
    project_id: int,
    request: MessageRequest,
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    SSE streaming endpoint for natural ChatGPT-like conversation.

    Streams LLM responses word-by-word as they're generated.
    This is the main conversational endpoint that users interact with.

    Args:
        project_id: Project context
        request: User message and context
        user: Current user
        db: Database session

    Returns:
        StreamingResponse with Server-Sent Events
    """
    try:
        # Get project
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Save user message to chat history
        from models.chat_message import MessageRole
        chat_repo = RepositoryFactory.get_chat_repository(db)
        await chat_repo.create_message(
            project_id=project_id,
            user_id=user.id,
            role=MessageRole.USER,
            content=request.message
        )

        # Extract data while session is active (before async generator)
        resume_json = project.resume_json
        user_id = user.id

        # Stream response
        async def event_generator() -> AsyncGenerator[str, None]:
            bot_response = ""  # Accumulate bot response for saving
            try:
                agent = ConversationalAgentService()

                # Stream the conversational response
                async for chunk in agent.stream_conversation(
                    message=request.message,
                    resume_json=resume_json,
                    context=request.context
                ):
                    bot_response += chunk  # Accumulate response
                    # Send SSE event
                    yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                    await asyncio.sleep(0)  # Allow other tasks to run

                # Save bot response to chat history
                # Need a new session since the original is closed
                if bot_response:
                    from config.database import SessionLocal
                    new_db = SessionLocal()
                    try:
                        new_chat_repo = RepositoryFactory.get_chat_repository(new_db)
                        await new_chat_repo.create_message(
                            project_id=project_id,
                            user_id=user_id,
                            role=MessageRole.BOT,
                            content=bot_response
                        )
                    finally:
                        new_db.close()

                # Send completion event
                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            except Exception as e:
                logger.error(f"Stream error: {e}", exc_info=True)
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # Disable nginx buffering
            }
        )

    except Exception as e:
        logger.error(f"Failed to start stream for project {project_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Stream failed: {str(e)}")


@router.get("/projects/{project_id}/history")
async def get_chat_history(
    project_id: int,
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Get chat history for a project.

    Returns:
        List of chat messages in chronological order
    """
    try:
        # Verify project ownership
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Get chat history
        chat_repo = RepositoryFactory.get_chat_repository(db)
        messages = await chat_repo.get_project_messages(project_id, limit=100)

        # Convert to response format
        return [
            {
                "role": msg.role.value,
                "content": msg.content,
                "created_at": msg.created_at.isoformat()
            }
            for msg in messages
        ]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get chat history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve chat history")


class TailoringRequest(BaseModel):
    proposal_text: str


@router.post("/projects/{project_id}/tailor-streaming")
async def tailor_resume_streaming(
    project_id: int,
    request: TailoringRequest,
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Tailor resume section-by-section with streaming progress updates.

    Args:
        project_id: Project to tailor
        proposal_text: The generated proposal with section instructions
        user: Current user
        db: Database session

    Returns:
        StreamingResponse with progress updates and final result
    """
    try:
        # Get project
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Extract data while session is active
        resume_json = project.resume_json
        user_id = user.id

        # Stream tailoring progress
        async def event_generator() -> AsyncGenerator[str, None]:
            tailored_resume_json = None
            try:
                from services.section_tailoring_service import SectionBySectionTailoringService
                from datetime import datetime, timezone

                tailoring_service = SectionBySectionTailoringService()

                # Stream the section-by-section tailoring
                async for chunk in tailoring_service.tailor_with_progress(
                    proposal_text=request.proposal_text,
                    current_resume_json=resume_json
                ):
                    # Check if this is the final result
                    if "__RESULT__" in chunk:
                        # Extract the tailored JSON
                        import re
                        result_match = re.search(r'__RESULT__(.*?)__END__', chunk, re.DOTALL)
                        if result_match:
                            tailored_resume_json = json.loads(result_match.group(1))
                            logger.info(f"Extracted tailored JSON for project {project_id}")

                    # Send SSE event
                    yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                    await asyncio.sleep(0)  # Allow other tasks to run

                # Update database with tailored resume (CRITICAL for OnlyOffice refresh)
                if tailored_resume_json:
                    logger.info(f"Updating database with tailored resume for project {project_id}")
                    from config.database import SessionLocal
                    new_db = SessionLocal()
                    try:
                        new_project_repo = RepositoryFactory.get_project_repository(new_db)
                        project_to_update = await new_project_repo.get_by_id(project_id)
                        if project_to_update:
                            project_to_update.resume_json = tailored_resume_json
                            project_to_update.updated_at = datetime.now(timezone.utc)
                            new_db.commit()
                            new_db.flush()  # Ensure commit is complete
                            logger.info(f"✅ Database updated for project {project_id} with new timestamp")
                        else:
                            logger.error(f"Project {project_id} not found for database update")
                    finally:
                        new_db.close()

                    # Small delay to ensure DB commit is complete
                    await asyncio.sleep(0.2)
                else:
                    logger.warning("No tailored JSON received, database not updated")

                # Send completion event
                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            except Exception as e:
                logger.error(f"Tailoring stream error: {e}", exc_info=True)
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )

    except Exception as e:
        logger.error(f"Failed to start tailoring stream for project {project_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Tailoring failed: {str(e)}")


@router.get("/test")
async def test_llm():
    """Test endpoint to verify LangChain is working"""
    try:
        from langchain_openai import ChatOpenAI
        from config.settings import Settings

        settings = Settings()
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",  # Use cheaper model for test
            temperature=0.7,
            openai_api_key=settings.OPENAI_API_KEY
        )

        response = await llm.ainvoke("Say hello in one word")

        return {
            "status": "success",
            "response": response.content
        }
    except Exception as e:
        logger.error(f"LLM test failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e)
        }


@router.post("/projects/{project_id}/tailor-parallel")
async def tailor_resume_parallel(
    project_id: int,
    request: Dict[str, Any] = Body(...),
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    NEW: Parallel section-based tailoring (40% faster!)

    Takes analysis result and executes focused tailoring functions
    in parallel for maximum speed.

    Optionally generates cover letter and recruiter email based on selected documents.

    Args:
        project_id: Project to tailor
        request: {
            "job_description": "...",  # Original JD
            "analysis": {              # Result from analyze_jd_and_resume()
                "job_summary": "50-word summary",
                "resume_score": 68,
                "proposed_changes": {
                    "professional_summary": "Emphasize backend...",
                    "experience": "Highlight cloud...",
                    ...
                }
            },
            "selected_documents": {  # Optional - which documents to generate
                "resume": true,
                "cover_letter": false,
                "recruiter_email": false
            }
        }
        user: Current user
        db: Database session

    Returns:
        {
            "success": true,
            "tailored_resume": {...},  # Updated resume_json
            "cover_letter": "...",     # Optional - if cover_letter was selected
            "recruiter_email": {...},  # Optional - if recruiter_email was selected
            "sections_updated": ["professional_summary", "experience", ...],
            "duration_seconds": 12.5
        }
    """
    try:
        import time
        start_time = time.time()

        # Get project
        project_repo = RepositoryFactory.get_project_repository(db)
        project = await project_repo.get_by_id(project_id)

        if not project or project.user_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")

        # Extract request data
        job_description = request.get("job_description", "")
        analysis = request.get("analysis", {})
        selected_documents = request.get("selected_documents", {
            "resume": True,
            "cover_letter": False,
            "recruiter_email": False
        })

        if not analysis or not analysis.get("proposed_changes"):
            raise HTTPException(
                status_code=400,
                detail="Analysis with proposed_changes is required. Call analyze_jd_and_resume() first."
            )

        logger.info(f"Starting parallel tailoring for project {project_id}")
        logger.info(f"Sections to tailor: {list(analysis.get('proposed_changes', {}).keys())}")
        logger.info(f"Selected documents: {selected_documents}")

        # Initialize response data
        response_data = {
            "success": True,
            "sections_updated": list(analysis.get("proposed_changes", {}).keys()),
            "resume_score_before": analysis.get("resume_score", 0),
            "job_summary": analysis.get("job_summary", "")
        }

        # Step 1: Tailor resume (always run if selected, default true)
        tailored_resume = None
        if selected_documents.get("resume", True):
            logger.info("Tailoring resume...")
            agent = ConversationalAgentService()
            tailored_resume = await agent.execute_parallel_tailoring(
                analysis=analysis,
                resume_json=project.resume_json
            )
            response_data["tailored_resume"] = tailored_resume

            # Update database with tailored resume
            project.resume_json = tailored_resume
            from datetime import datetime, timezone
            project.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(project)
            logger.info("✅ Resume tailored and saved to database")

        # Step 2: Generate cover letter (if selected)
        if selected_documents.get("cover_letter", False):
            logger.info("Generating cover letter...")
            try:
                from services.agent_tools import generate_cover_letter
                from datetime import datetime, timezone

                # Use tailored resume if available, otherwise original
                resume_to_use = tailored_resume if tailored_resume else project.resume_json

                cover_letter_result = generate_cover_letter(
                    resume_json=resume_to_use,
                    job_description=job_description,
                    company_name=None,  # Will be extracted from JD
                    hiring_manager=None
                )

                if cover_letter_result["success"]:
                    # Save to database
                    project.cover_letter_text = cover_letter_result["cover_letter"]
                    project.cover_letter_generated_at = datetime.now(timezone.utc)
                    db.commit()
                    db.refresh(project)

                    response_data["cover_letter"] = cover_letter_result["cover_letter"]
                    logger.info("✅ Cover letter generated and saved to database")
                else:
                    logger.error(f"Cover letter generation failed: {cover_letter_result.get('message')}")
                    response_data["cover_letter_error"] = cover_letter_result.get("message", "Failed to generate")
            except Exception as e:
                logger.error(f"Cover letter generation error: {e}", exc_info=True)
                response_data["cover_letter_error"] = str(e)

        # Step 3: Generate recruiter email (if selected)
        if selected_documents.get("recruiter_email", False):
            logger.info("Generating recruiter email...")
            try:
                from services.agent_tools import generate_recruiter_email
                from datetime import datetime, timezone

                # Use tailored resume if available, otherwise original
                resume_to_use = tailored_resume if tailored_resume else project.resume_json

                email_result = generate_recruiter_email(
                    resume_json=resume_to_use,
                    job_description=job_description,
                    company_name=None,  # Will be extracted from JD
                    job_title=None      # Will be extracted from JD
                )

                if email_result["success"]:
                    # Save to database (store subject + body together)
                    email_text = f"Subject: {email_result['subject']}\n\n{email_result['body']}"
                    project.email_body_text = email_text
                    project.email_generated_at = datetime.now(timezone.utc)
                    db.commit()
                    db.refresh(project)

                    response_data["recruiter_email"] = {
                        "subject": email_result["subject"],
                        "body": email_result["body"]
                    }
                    logger.info("✅ Recruiter email generated and saved to database")
                else:
                    logger.error(f"Recruiter email generation failed: {email_result.get('message')}")
                    response_data["recruiter_email_error"] = email_result.get("message", "Failed to generate")
            except Exception as e:
                logger.error(f"Recruiter email generation error: {e}", exc_info=True)
                response_data["recruiter_email_error"] = str(e)

        duration = time.time() - start_time
        response_data["duration_seconds"] = round(duration, 2)

        logger.info(f"✅ Document generation complete for project {project_id} in {duration:.2f}s")

        # Log cost summary for this tailoring session
        log_session_summary()
        reset_session()  # Reset for next tailoring

        return response_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Parallel tailoring failed for project {project_id}: {e}", exc_info=True)

        # Better error messages for common issues
        error_message = str(e)
        if "429" in error_message or "quota" in error_message.lower():
            raise HTTPException(
                status_code=429,
                detail="OpenAI API quota exceeded. Please check your API key and billing settings."
            )
        elif "401" in error_message or "authentication" in error_message.lower():
            raise HTTPException(
                status_code=401,
                detail="OpenAI API authentication failed. Please check your API key."
            )
        else:
            raise HTTPException(status_code=500, detail=f"Tailoring failed: {str(e)}")


@router.post("/analyze-only")
async def analyze_only(request: Dict[str, Any] = Body(...)):
    """
    Lightweight endpoint: ONLY analyze JD and Resume (NO tailoring).

    This endpoint is used when user clicks "Proceed" after streaming analysis.
    It provides the structured analysis needed for the authenticated tailoring endpoint.

    Cost: ~1 LLM call (much cheaper than test-parallel-tailoring which does 5 calls)

    Request body:
    {
        "job_description": "Senior Software Engineer...",
        "resume_json": {...}
    }

    Returns ONLY analysis (no tailored resume)
    """
    try:
        import time

        jd = request.get("job_description", "")
        resume_json = request.get("resume_json", {})

        if not jd or not resume_json:
            raise HTTPException(
                status_code=400,
                detail="Both job_description and resume_json are required"
            )

        agent = ConversationalAgentService()

        # ONLY do analysis - no tailoring!
        logger.info("Analyzing JD and Resume (lightweight, no tailoring)...")
        start_time = time.time()
        analysis = await agent.analyze_jd_and_resume(jd, resume_json)
        analysis_time = time.time() - start_time

        return {
            "success": True,
            "analysis": analysis,
            "performance": {
                "analysis_time": round(analysis_time, 2),
                "sections_to_tailor": len(analysis.get("proposed_changes", {}))
            }
        }

    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        error_message = str(e)

        if "429" in error_message or "quota" in error_message.lower():
            raise HTTPException(
                status_code=429,
                detail="OpenAI API quota exceeded. Please check your OpenAI account."
            )
        elif "401" in error_message or "authentication" in error_message.lower():
            raise HTTPException(
                status_code=401,
                detail="OpenAI API authentication failed. Please check your API key."
            )
        else:
            raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
