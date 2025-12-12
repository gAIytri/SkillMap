"""
Intent Handlers - Intent classification and request handling

This module contains all the functions for:
- classify_intent: Classify user intent (4 types)
- check_protected_section_modification: Validate protected sections
- handle_protected_section_request: Handle protected section requests
- handle_invalid_intent: Handle invalid/off-topic messages
- handle_job_description: Handle JD paste
- handle_resume_modification: Handle resume modification requests
- handle_general_inquiry: Handle general questions
- parse_visual_proposal_to_structured: Parse visual to structured format
"""
import logging
import json
import asyncio
from typing import Dict, Any, AsyncGenerator
from langchain.prompts import ChatPromptTemplate
from utils.cost_tracker import estimate_tokens
from services.tailoring_functions import analyze_jd_and_resume

logger = logging.getLogger(__name__)


async def classify_intent(
    message: str,
    context: Dict[str, Any],
    fast_llm
) -> str:
    """
    LLM-HEAVY Intent Classification with High Accuracy

    Strategy:
    1. Quick sanity checks (empty, gibberish) - ~0ms
    2. LLM PRIMARY classification with confidence - ~500ms
    3. Secondary validation if confidence < 0.8 - ~500ms additional

    Goal: Minimize false positives, handle edge cases properly
    """

    # ========== STEP 1: QUICK SANITY CHECKS (Fast Path) ==========
    message_stripped = message.strip()

    # Empty or too short
    if len(message_stripped) == 0:
        logger.info("Intent: INVALID (empty message)")
        return "INVALID"

    # Single word messages (likely invalid unless specific commands)
    if len(message_stripped.split()) == 1:
        logger.info("Intent: INVALID (single word)")
        return "INVALID"

    # Pure gibberish detection (optional - can be handled by LLM)
    if len(message_stripped) > 500 and not any(c.isalpha() for c in message_stripped):
        logger.info("Intent: INVALID (no alphabetic characters)")
        return "INVALID"

    # ========== STEP 2: LLM PRIMARY CLASSIFICATION ==========
    logger.info("Intent: Using LLM for primary classification")

    try:
        # Get context information
        has_proposal = context.get("proposal") is not None

        # Primary classification prompt (detailed and robust)
        classification_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert intent classifier for a resume tailoring assistant.

Your task: Classify the user's message into EXACTLY ONE of these 4 intents.

**INTENT DEFINITIONS:**

1. **JOB_DESCRIPTION**
   - User pasted/provided a job posting or job description
   - Can be ANY LENGTH (short or long)
   - Contains hiring requirements, role details, or job qualifications
   - Examples:
     * Full job postings (long)
     * Short job briefs: "Senior Python Dev, 5+ yrs, ML/AI"
     * Role descriptions from LinkedIn/Indeed
     * "Looking for: Software Engineer with React experience"

2. **RESUME_MODIFICATION**
   - User wants to change/modify something in their resume
   - Explicit requests to add/remove/update content
   - Examples:
     * "Change my summary to focus on Python"
     * "Add machine learning to skills"
     * "Make my projects section shorter"
     * "Remove the first bullet point"

3. **GENERAL_INQUIRY**
   - Questions about resume improvements
   - Requests for advice or feedback
   - Conversational questions about their resume
   - Examples:
     * "How can I improve my summary?"
     * "Should I include my GPA?"
     * "What skills are most important?"
     * "Is my experience section too long?"

4. **INVALID**
   - Anything NOT related to resumes, jobs, or career
   - Random chat, greetings, off-topic
   - Spam or gibberish
   - Examples:
     * "hello"
     * "what's the weather?"
     * "tell me a joke"

**CRITICAL RULES:**

1. **JD Detection Accuracy:**
   - A message about creating a JD is NOT a JD itself
   - "Write me a job description for X" → GENERAL_INQUIRY (not JOB_DESCRIPTION)
   - "I want a job description with Python skills" → GENERAL_INQUIRY
   - Actual JD: Must contain HIRING intent (company seeking candidate)

2. **Short JDs are valid:**
   - "Senior Dev, 5 yrs, Python/React" → JOB_DESCRIPTION
   - Don't require minimum length for JDs

3. **Modification vs Inquiry:**
   - "Change X" → RESUME_MODIFICATION (action)
   - "Should I change X?" → GENERAL_INQUIRY (question)

4. **False positive prevention:**
   - "Add experience with job descriptions" → RESUME_MODIFICATION (not JD)
   - "I work on creating job postings" → GENERAL_INQUIRY (talking about JDs, not providing one)

**OUTPUT FORMAT:**

Respond with JSON containing:
{{
  "intent": "JOB_DESCRIPTION|RESUME_MODIFICATION|GENERAL_INQUIRY|INVALID",
  "confidence": 0.0-1.0,
  "reasoning": "brief explanation (one sentence)"
}}

**EXAMPLES:**

Input: "Senior Software Engineer, 5+ years Python, ML/AI experience, remote"
Output: {{"intent": "JOB_DESCRIPTION", "confidence": 0.95, "reasoning": "Short job posting with role requirements"}}

Input: "I want to add a job description section to my resume"
Output: {{"intent": "RESUME_MODIFICATION", "confidence": 0.9, "reasoning": "User wants to modify resume structure"}}

Input: "Write me a job description for a data scientist role"
Output: {{"intent": "GENERAL_INQUIRY", "confidence": 0.85, "reasoning": "User asking for help creating JD, not providing one"}}

Input: "Change my summary to focus on leadership"
Output: {{"intent": "RESUME_MODIFICATION", "confidence": 0.95, "reasoning": "Explicit modification request"}}

Input: "hello how are you"
Output: {{"intent": "INVALID", "confidence": 0.99, "reasoning": "Casual greeting, not resume-related"}}

Be precise. Focus on intent, not keywords."""),
            ("user", """User message: {message}

Context: {context_info}

Classify this message:""")
        ])

        chain = classification_prompt | fast_llm
        result = await chain.ainvoke({
            "message": message,
            "context_info": "Has existing proposal" if has_proposal else "No proposal yet"
        })

        # Parse JSON response
        content = result.content.strip()
        # Remove markdown code blocks if present
        content = content.replace("```json", "").replace("```", "").strip()

        classification = json.loads(content)
        intent = classification.get("intent", "INVALID")
        confidence = classification.get("confidence", 0.0)
        reasoning = classification.get("reasoning", "")

        logger.info(f"Intent: {intent} (confidence: {confidence:.2f}, reasoning: {reasoning})")

        # ========== STEP 3: CONFIDENCE-BASED VALIDATION ==========
        # If confidence is low, run secondary validation
        if confidence < 0.8:
            logger.info(f"Low confidence ({confidence:.2f}), running secondary validation...")

            # Secondary validation with different prompt angle
            validation_prompt = ChatPromptTemplate.from_messages([
                ("system", """Double-check this classification. Be extra careful with:

1. **JOB_DESCRIPTION** detection:
   - Must be an ACTUAL job posting (company hiring)
   - NOT a request to create/write a JD
   - NOT talking about JDs in general

2. **INVALID** detection:
   - Completely off-topic to resumes/jobs/career
   - Random chat or greetings
   - Spam

Respond with JSON:
{{"is_correct": true/false, "corrected_intent": "INTENT_TYPE if wrong, null if correct", "confidence": 0.0-1.0}}"""),
                ("user", """Original message: {message}

Classified as: {intent}
Reasoning: {reasoning}

Is this classification correct?""")
            ])

            chain = validation_prompt | fast_llm
            validation = await chain.ainvoke({
                "message": message,
                "intent": intent,
                "reasoning": reasoning
            })

            val_content = validation.content.strip().replace("```json", "").replace("```", "").strip()
            val_result = json.loads(val_content)

            if not val_result.get("is_correct", True):
                corrected_intent = val_result.get("corrected_intent", intent)
                logger.info(f"Intent CORRECTED: {intent} → {corrected_intent}")
                intent = corrected_intent
            else:
                logger.info(f"Intent VALIDATED: {intent}")

        return intent

    except Exception as e:
        logger.error(f"Intent classification failed: {e}")
        # Fallback: treat as invalid to be safe
        return "INVALID"


async def check_protected_section_modification(message: str, fast_llm) -> bool:
    """
    Check if user is trying to modify protected sections (personal info or education).

    Returns True if attempting to modify protected sections, False otherwise.
    """
    logger.info("Checking if modification targets protected sections...")

    check_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a validator for a resume tailoring system.

Your task: Determine if the user is trying to modify PROTECTED sections.

**PROTECTED SECTIONS (SkillMap does NOT modify these):**
1. **Personal Information:**
   - Name
   - Email address
   - Phone number
   - Physical address
   - LinkedIn URL
   - GitHub URL
   - Portfolio links
   - Any contact information

2. **Education:**
   - Degrees (Bachelor's, Master's, PhD, etc.)
   - Universities/Schools
   - Graduation dates
   - GPA
   - Coursework
   - Academic achievements
   - Certifications (academic degrees)

**ALLOWED SECTIONS (SkillMap CAN modify these):**
- Professional Summary ✅
- Work Experience ✅
- Projects ✅
- Technical Skills ✅
- Professional Certifications (non-academic, like AWS, Google Cloud) ✅

**Examples:**

Input: "Change my email to xyz@gmail.com"
Output: {{"is_protected": true, "section": "personal_info", "reasoning": "Attempting to modify email address"}}

Input: "Update my education to Stanford University"
Output: {{"is_protected": true, "section": "education", "reasoning": "Attempting to modify university"}}

Input: "Add MBA to my education"
Output: {{"is_protected": true, "section": "education", "reasoning": "Attempting to add degree"}}

Input: "Change my name to John Doe"
Output: {{"is_protected": true, "section": "personal_info", "reasoning": "Attempting to modify name"}}

Input: "Add Python to my skills"
Output: {{"is_protected": false, "section": "skills", "reasoning": "Skills modification is allowed"}}

Input: "Make my summary focus on backend"
Output: {{"is_protected": false, "section": "summary", "reasoning": "Professional summary modification is allowed"}}

Input: "Remove my first project"
Output: {{"is_protected": false, "section": "projects", "reasoning": "Projects modification is allowed"}}

**OUTPUT FORMAT:**
{{
  "is_protected": true/false,
  "section": "personal_info|education|allowed_section",
  "reasoning": "brief explanation"
}}

Be strict: If there's ANY mention of modifying personal info or education, return true."""),
        ("user", """User's request:
{message}

Is this attempting to modify protected sections?""")
    ])

    try:
        chain = check_prompt | fast_llm
        result = await chain.ainvoke({"message": message})

        content = result.content.strip().replace("```json", "").replace("```", "").strip()
        check_result = json.loads(content)

        is_protected = check_result.get("is_protected", False)
        section = check_result.get("section", "unknown")
        reasoning = check_result.get("reasoning", "")

        logger.info(f"Protected check: {is_protected} (section: {section}, reasoning: {reasoning})")
        return is_protected

    except Exception as e:
        logger.error(f"Protected section check failed: {e}")
        # If check fails, allow the modification (fail open)
        return False


async def handle_protected_section_request() -> AsyncGenerator[str, None]:
    """
    Handle requests to modify protected sections.

    Response: Polite message explaining that SkillMap doesn't modify personal info or education.
    """
    yield "I'm sorry, but I cannot modify personal information or education details.\n\n"
    await asyncio.sleep(0.1)

    yield "**What I cannot change:**\n"
    yield "• Personal info (name, email, phone, address, links)\n"
    yield "• Education (degrees, universities, GPA, coursework)\n\n"
    await asyncio.sleep(0.1)

    yield "**What I can help with:**\n"
    yield "• Professional Summary - tailoring your headline and profile\n"
    yield "• Work Experience - highlighting relevant projects and skills\n"
    yield "• Projects - showcasing technical work\n"
    yield "• Technical Skills - adding/organizing technologies\n\n"
    await asyncio.sleep(0.1)

    yield "Please ask me to modify any of the allowed sections, or paste a job description for tailoring suggestions!"


async def handle_invalid_intent() -> AsyncGenerator[str, None]:
    """
    Handle invalid/off-topic messages.

    Response: Professional message saying I can help with resume enhancing.
    """
    yield "I'm here to help you enhance your resume! Please:\n"
    yield "• Paste a job description to get tailoring suggestions\n"
    yield "• Ask questions about improving your resume\n"
    yield "• Request specific changes to your resume sections"


async def handle_job_description(
    message: str,
    resume_json: Dict[str, Any],
    llm,
    simple_tailoring_llm
) -> AsyncGenerator[str, None]:
    """
    Handle JD paste - Generate analysis + proposed changes.

    Response format:
    a) Icon (no color) + "Analyzing"
    b) 2-3 sentence job summarization
    c) Resume Match percentage
    d) What needs to be better - 2-3 sentences
    e) Proposed changes
    """
    # Show analyzing message (no color icon)
    yield "🔍 Analyzing...\n\n"
    await asyncio.sleep(0.5)  # Brief pause for UX

    resume_json_str = json.dumps(resume_json, indent=2)

    # ========== ANALYSIS + MATCH SCORE ==========
    analysis_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a professional resume consultant.

Provide analysis in this EXACT format:

**Job Summary:**
• **Role:** [Job title and seniority level]
• **Key Requirements:**
  • [Requirement 1]
  • [Requirement 2]
  • [Requirement 3]
• **Focus Areas:** [Technical skills or domain expertise]

**Resume Match: [X]%**

**What needs to be better:**
• [Gap 1 - MAX 10 words]
• [Gap 2 - MAX 10 words]
• [Gap 3 - MAX 10 words]

CRITICAL:
- Use proper bullet points (•) not hyphens (-)
- Use "you/your" (NOT "the candidate")
- Bold the labels using **Label:**
- MAXIMUM 3 bullets for "What needs to be better"
- Each bullet MUST be under 10 words - be extremely concise
- Give realistic match percentage (0-100)
- Example good bullet: "Add Azure experience and certifications"
- Example bad bullet: "Expand your knowledge and experience with Azure: While you have demonstrated solid skills in AWS..."
"""),
        ("user", """Job Description:
{jd}

Resume:
{resume}

Provide brief analysis:""")
    ])

    chain = analysis_prompt | llm

    # Stream analysis
    analysis_text = ""
    async for chunk in chain.astream({"jd": message, "resume": resume_json_str}):
        if hasattr(chunk, 'content') and chunk.content:
            yield chunk.content
            analysis_text += chunk.content  # Accumulate for cost tracking
            await asyncio.sleep(0.015)

    # Track cost for streaming analysis (estimate tokens since streaming doesn't provide usage)
    from utils.cost_tracker import track_llm_call
    track_llm_call(
        model="gpt-3.5-turbo",  # self.llm is now GPT-3.5
        operation="streaming_jd_analysis",
        input_tokens=estimate_tokens(message + resume_json_str),
        output_tokens=estimate_tokens(analysis_text)
    )

    yield "\n\n"

    # ========== GET STRUCTURED ANALYSIS (ONE SOURCE OF TRUTH!) ==========
    logger.info("Getting structured analysis...")
    structured_analysis = await analyze_jd_and_resume(message, resume_json, simple_tailoring_llm)
    proposed_changes = structured_analysis.get('proposed_changes', {})

    logger.info(f"Structured analysis sections: {list(proposed_changes.keys())}")

    # ========== FORMAT STRUCTURED → VISUAL (NO LLM CALL!) ==========
    # This ensures visual and structured are IDENTICAL!
    yield "__PROPOSAL_START__\n"

    # Build visual proposal from structured data
    visual_proposal = "**Proposed Changes:**\n\n"

    # Map structured keys to display names
    section_display_names = {
        "professional_summary": "Professional Summary",
        "experience": "Experience",
        "projects": "Projects",
        "skills": "Skills to Add",
        "education": "Education",
        "certifications": "Certifications"
    }

    for section_key, instruction in proposed_changes.items():
        display_name = section_display_names.get(section_key, section_key.replace('_', ' ').title())
        visual_proposal += f"**{display_name}**\n{instruction}\n\n"

    # Stream the formatted proposal (simulate streaming for UX)
    for i in range(0, len(visual_proposal), 10):  # Chunk by 10 chars
        chunk = visual_proposal[i:i+10]
        yield chunk
        await asyncio.sleep(0.015)  # Same delay as before for smooth UX

    yield "\n__PROPOSAL_END__\n"

    logger.info("Visual proposal formatted from structured analysis (100% consistent!)")

    # Send event to frontend with SAME structured analysis
    yield f"__EVENT__{json.dumps({
        'type': 'proposal_generated',
        'job_description': message,
        'visual_proposal': visual_proposal,
        'structured_analysis': structured_analysis  # ✅ ONE source of truth!
    })}__END__\n"


async def handle_resume_modification(
    message: str,
    proposal: Dict[str, Any],
    resume_json: Dict[str, Any],
    llm
) -> AsyncGenerator[str, None]:
    """
    Handle user's modification request to their resume.

    Create a clear proposal showing exactly what will be changed.
    """
    yield "🔍 Analyzing...\n\n"
    await asyncio.sleep(0.5)

    resume_json_str = json.dumps(resume_json, indent=2)
    has_existing_proposal = proposal and isinstance(proposal, dict) and proposal.get('visual_proposal')

    # ========== ACKNOWLEDGMENT ==========
    ack_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a professional resume expert assistant.

Acknowledge the user's change request in 1 concise sentence.

Examples:
- "I'll update your professional summary"
- "I'll add those skills to your resume"
- "I'll modify your projects section"

Be direct and professional."""),
        ("user", "Change request: {message}")
    ])

    async for chunk in (ack_prompt | llm).astream({"message": message}):
        if hasattr(chunk, 'content') and chunk.content:
            yield chunk.content
            await asyncio.sleep(0.015)

    yield "\n\n"

    # ========== GENERATE PROPOSAL ==========
    yield "__PROPOSAL_START__\n"

    # Single unified prompt for both scenarios
    modification_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior resume expert. The user wants to make specific changes to their resume.

Your task: Create a complete updated proposal showing what will be changed.

**CRITICAL APPROACH:**
1. **READ user's request carefully** - understand what they want
2. **LOOK AT actual resume content** - find specific text/sections that match their intent
3. **BE SPECIFIC** - reference actual text, bullet points, or content you see
4. **AVOID VAGUE** - don't say "remove multiple technologies" if you can say "replace 'TensorFlow/PyTorch' with single technology"

**Two scenarios:**

**Scenario A: No previous proposal exists**
→ Create NEW proposal based on user's request
→ Include only sections user mentions

**Scenario B: Previous proposal exists (user is UPDATING it)**
→ START with ALL sections from previous proposal
→ Update only the section(s) user mentions in their request
→ Keep other sections from previous proposal UNCHANGED
→ Output the COMPLETE updated proposal with ALL sections

Output format:
**Proposed Changes:**

**[Section Name]**
[Specific instruction referencing actual content - be clear and actionable]

**Examples of GOOD vs BAD proposals:**

User: "remove x/y technology references"
Resume has: "TensorFlow/PyTorch", "Docker/Kubernetes"
❌ BAD: "Remove multiple technology references" (too vague!)
✅ GOOD: "Replace 'TensorFlow/PyTorch' with 'TensorFlow', replace 'Docker/Kubernetes' with 'Docker'"

User: "make projects shorter"
Resume has: 4 bullets per project
❌ BAD: "Condense projects" (how much? which bullets?)
✅ GOOD: "Reduce each project to 2-3 bullets, keeping key achievements"

User: "add Docker to experience"
Resume has: TechNova job with workflow automation
❌ BAD: "Add Docker to experience" (which bullets?)
✅ GOOD: "Add Docker to TechNova's workflow automation bullet"

**Key principle:** Look at actual resume content and be specific about what to change."""),
        ("user", """User's change request:
{request}

Current resume:
{resume}

{context}

Create complete updated proposal with SPECIFIC instructions:""")
    ])

    # Extract visual proposal text from proposal object (frontend sends {visual_proposal, structured_analysis})
    if has_existing_proposal:
        previous_visual = proposal.get('visual_proposal', '')
        context_str = f"Previous proposal:\n{previous_visual}"
    else:
        context_str = "No previous proposal."

    proposal_text = ""
    async for chunk in (modification_prompt | llm).astream({
        "request": message,
        "resume": resume_json_str,
        "context": context_str
    }):
        if hasattr(chunk, 'content') and chunk.content:
            yield chunk.content
            proposal_text += chunk.content
            await asyncio.sleep(0.015)

    yield "\n__PROPOSAL_END__\n"

    # Parse visual proposal into structured format
    structured_analysis = parse_visual_proposal_to_structured(proposal_text)
    logger.info(f"Parsed structured analysis: {list(structured_analysis.get('proposed_changes', {}).keys())}")

    # Send event to frontend with structured analysis
    event_type = 'proposal_updated' if has_existing_proposal else 'proposal_generated'
    yield f"__EVENT__{json.dumps({
        'type': event_type,
        'visual_proposal': proposal_text,
        'structured_analysis': structured_analysis  # ✅ Include structured data for Proceed!
    })}__END__\n"


def parse_visual_proposal_to_structured(visual_proposal: str) -> Dict[str, Any]:
    """
    Parse visual proposal text into structured format for tailoring.

    Input format:
    **Proposed Changes:**

    **Professional Summary**
    Add Docker and Kubernetes experience

    **Experience**
    Emphasize deployment work

    Output format:
    {
        "proposed_changes": {
            "professional_summary": "Add Docker and Kubernetes experience",
            "experience": "Emphasize deployment work"
        }
    }
    """
    proposed_changes = {}

    # Section mapping (display name → key)
    section_mapping = {
        "Professional Summary": "professional_summary",
        "Experience": "experience",
        "Projects": "projects",
        "Skills to Add": "skills",
        "Skills": "skills",
        "Education": "education",
        "Certifications": "certifications"
    }

    # Split by ** markers to find sections
    lines = visual_proposal.split('\n')
    current_section = None
    current_content = []

    for line in lines:
        line = line.strip()

        # Check if this is a section header
        if line.startswith('**') and line.endswith('**'):
            # Save previous section if exists
            if current_section and current_content:
                content = ' '.join(current_content).strip()
                if content:
                    proposed_changes[current_section] = content

            # Start new section
            section_name = line.strip('*').strip()
            if section_name in section_mapping:
                current_section = section_mapping[section_name]
                current_content = []
            elif section_name != "Proposed Changes":  # Ignore the "Proposed Changes" header
                # Unknown section, skip
                current_section = None
                current_content = []
        elif current_section and line:
            # Add content to current section
            current_content.append(line)

    # Save last section
    if current_section and current_content:
        content = ' '.join(current_content).strip()
        if content:
            proposed_changes[current_section] = content

    return {
        "proposed_changes": proposed_changes
    }


async def handle_general_inquiry(
    message: str,
    resume_json: Dict[str, Any],
    llm
) -> AsyncGenerator[str, None]:
    """
    Handle general questions about resume improvements.

    Response format:
    a) Icon (no color) + "Analyzing"
    b) Stream conversation normally
    """
    # Show analyzing message
    yield "🔍 Analyzing...\n\n"
    await asyncio.sleep(0.5)

    resume_json_str = json.dumps(resume_json, indent=2)

    # ========== CONVERSATIONAL RESPONSE ==========
    conversation_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a professional resume consultant.

Answer the user's question about resume improvements in a helpful, conversational way.

RULES:
- Use "you/your" (NOT "the candidate")
- Be concise but informative (2-4 sentences)
- Provide actionable advice
- Reference their resume when relevant
- NO emojis"""),
        ("user", """Question: {message}

Resume:
{resume}

Provide helpful answer:""")
    ])

    chain = conversation_prompt | llm

    # Stream response
    async for chunk in chain.astream({"message": message, "resume": resume_json_str}):
        if hasattr(chunk, 'content') and chunk.content:
            yield chunk.content
            await asyncio.sleep(0.015)
