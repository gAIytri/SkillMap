"""
Conversational Agent Service - Clean Workflow (No Tailoring Execution)

Simple, clean workflow:
1. Classify intent into 4 types: INVALID, JOB_DESCRIPTION, RESUME_MODIFICATION, GENERAL_INQUIRY
2. Route to appropriate handler
3. Stream responses naturally

NO tailoring execution - only proposal generation.

This is the main orchestrator - all logic is in helper modules:
- intent_handlers.py: Intent classification and request handling
- tailoring_functions.py: All resume section tailoring logic
"""
import logging
from typing import Dict, Any, AsyncGenerator
from langchain_openai import ChatOpenAI
from config.settings import Settings

# Import helper modules
from services.intent_handlers import (
    classify_intent,
    check_protected_section_modification,
    handle_protected_section_request,
    handle_invalid_intent,
    handle_job_description,
    handle_resume_modification,
    handle_general_inquiry
)
from services.tailoring_functions import (
    analyze_jd_and_resume,
    tailor_professional_summary,
    tailor_experience,
    tailor_projects,
    tailor_skills,
    tailor_generic_section,
    execute_parallel_tailoring
)

logger = logging.getLogger(__name__)
settings = Settings()


class ConversationalAgentService:
    """
    Clean conversational AI for resume analysis and proposals.

    Workflow:
    1. User message → Classify intent (4 types)
    2. Route to handler
    3. Stream natural response

    NO TAILORING EXECUTION - Only analysis and proposals
    """

    def __init__(self):
        # Primary LLM for conversation and proposals
        # CHANGED TO GPT-3.5 for cheap testing (user request)
        self.llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=True
        )

        # Fast LLM for validation
        self.fast_llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=False
        )

        # HYBRID APPROACH - Save money by using GPT-3.5 for simple tasks
        # GPT-3.5-turbo for simple tailoring (skills, summary, analysis)
        self.simple_tailoring_llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.3,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=False
        )

        # GPT-3.5 for complex tailoring (experience, projects)
        # CHANGED TO GPT-3.5 for cheap testing (user request)
        self.complex_tailoring_llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.3,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=False
        )

        # Alias for backward compatibility
        self.tailoring_llm = self.complex_tailoring_llm

    async def stream_conversation(
        self,
        message: str,
        resume_json: Dict[str, Any],
        context: Dict[str, Any]
    ) -> AsyncGenerator[str, None]:
        """
        Main entry point for conversation streaming.

        Workflow:
        1. Classify intent (4 types)
        2. Route to appropriate handler
        3. Stream response
        """
        logger.info(f"Processing message (length: {len(message)})")

        # ========== STEP 1: CLASSIFY INTENT ==========
        intent = await classify_intent(message, context, self.fast_llm)
        logger.info(f"Classified intent: {intent}")

        # ========== STEP 1.5: VALIDATE PROTECTED SECTIONS FOR RESUME_MODIFICATION ==========
        if intent == "RESUME_MODIFICATION":
            is_protected = await check_protected_section_modification(message, self.fast_llm)
            if is_protected:
                logger.info("User attempted to modify protected section (personal info/education)")
                async for chunk in handle_protected_section_request():
                    yield chunk
                return  # Stop here, don't proceed with modification

        # ========== STEP 2: ROUTE TO HANDLER ==========
        if intent == "INVALID":
            async for chunk in handle_invalid_intent():
                yield chunk

        elif intent == "JOB_DESCRIPTION":
            async for chunk in handle_job_description(message, resume_json, self.llm, self.simple_tailoring_llm):
                yield chunk

        elif intent == "RESUME_MODIFICATION":
            proposal = context.get("proposal", {})
            async for chunk in handle_resume_modification(message, proposal, resume_json, self.llm):
                yield chunk

        elif intent == "GENERAL_INQUIRY":
            async for chunk in handle_general_inquiry(message, resume_json, self.llm):
                yield chunk

    # ========== EXPOSE TAILORING FUNCTIONS (for backward compatibility) ==========
    # These are used by routers/projects.py for tailoring execution

    async def analyze_jd_and_resume(self, jd: str, resume_json: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze JD and resume - wrapper for tailoring_functions.analyze_jd_and_resume"""
        return await analyze_jd_and_resume(jd, resume_json, self.simple_tailoring_llm)

    async def execute_parallel_tailoring(self, analysis: Dict[str, Any], resume_json: Dict[str, Any]) -> Dict[str, Any]:
        """Execute parallel tailoring - wrapper for tailoring_functions.execute_parallel_tailoring"""
        return await execute_parallel_tailoring(
            analysis,
            resume_json,
            self.simple_tailoring_llm,
            self.complex_tailoring_llm
        )
