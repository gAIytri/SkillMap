"""
Tailoring Functions - All resume section tailoring logic

This module contains all the functions for tailoring specific resume sections:
- analyze_jd_and_resume: Analyze job description and resume
- tailor_professional_summary: Tailor summary section
- tailor_experience: Tailor experience section
- tailor_projects: Tailor projects section
- tailor_skills: Tailor skills section
- tailor_generic_section: Tailor any other section
- execute_parallel_tailoring: Execute all tailoring in parallel
"""
import logging
import json
import asyncio
import time
from typing import Dict, Any
from langchain.prompts import ChatPromptTemplate
from utils.cost_tracker import track_llm_call, estimate_tokens

logger = logging.getLogger(__name__)


async def analyze_jd_and_resume(
    jd: str,
    resume_json: Dict[str, Any],
    simple_tailoring_llm
) -> Dict[str, Any]:
    """
    STEP 1: Analyze JD and Resume

    Returns structured analysis with:
    - job_summary: 50 word summary
    - resume_score: 0-100 match percentage
    - proposed_changes: Dict of section names → what needs improvement
    """
    logger.info("Analyzing JD and Resume...")

    resume_json_str = json.dumps(resume_json, indent=2)

    analysis_prompt = ChatPromptTemplate.from_messages([
        ("system", """Analyze the job description and resume. Return structured JSON.

**OUTPUT FORMAT:**

{{
  "job_summary": "• **Role:** [title] • **Requirements:** [top 3-4] • **Focus:** [key skills]",
  "resume_score": 75,
  "proposed_changes": {{
    "professional_summary": "...",
    "experience": "...",
    "projects": "...",
    "skills": "..."
  }}
}}

**RULES:**

1. **job_summary**: Under 50 words, use bullets (•) and bold **labels**
2. **resume_score**: 0-100 integer based on job relevance

3. **proposed_changes** - These instructions will be shown to the USER and used for tailoring:

   **Write professional, specific, positive instructions that clearly state:**
   - WHICH specific technologies from the job to add/emphasize (use exact names)
   - WHERE they belong (mention specific work/projects/domain context)
   - Think: "What specific enhancements would make this resume match the job better?"

   **Guidelines for good instructions:**

   ✅ **Be specific about context:**
   - Good: "Add LangChain and FAISS to LLM-powered catalog management work"
   - Good: "Emphasize TypeScript backend experience in workflow automation"
   - Good: "Highlight LangChain in DocuMind's conversational interface"
   - Bad: "Add LangChain to experience" (where? which bullets?)
   - Bad: "Weave FAISS into projects" (which project?)

   ✅ **Use exact technology names from job:**
   - Good: "Add LangChain, Hugging Face, spaCy for NLP work"
   - Bad: "Add relevant AI frameworks" (which ones?)

   ✅ **Match technologies to relevant context:**
   - Add LangChain/FAISS to AI/LLM work
   - Add Docker/Kubernetes to deployment/infrastructure work
   - Add TypeScript to backend development work
   - Consider what actually makes sense together

   ✅ **User-facing and professional:**
   - These are shown to users, so be clear and positive
   - State what TO enhance, not what NOT to do
   - Professional tone

**EXAMPLES:**

Professional Summary:
✅ "Emphasize LangChain, FAISS, and TypeScript backend experience in AI/ML systems"
✅ "Highlight NLP and LLM integration expertise with focus on production systems"

Experience:
✅ "Add LangChain and FAISS to the LLM-powered catalog agent work at TechNova"
✅ "Emphasize TypeScript backend development in the workflow automation system"

Projects:
✅ "Highlight LangChain in DocuMind's conversational interface and RAG system"
✅ "Add Docker and Kubernetes to deployment and infrastructure projects"

Skills:
✅ "Add NLP, Hugging Face, spaCy; prioritize AI/LLM technologies"
✅ "Add missing: PyTorch, TensorFlow, NLTK; reorder to emphasize ML/AI skills"

**Remember:** Instructions should be specific enough to guide precise tailoring while remaining professional for user display."""),
        ("user", """Job Description:
{jd}

Resume:
{resume}

Analyze and provide specific, professional enhancement instructions:""")
    ])

    # Use GPT-3.5 for analysis (simple task, saves money!)
    chain = analysis_prompt | simple_tailoring_llm
    result = await chain.ainvoke({"jd": jd, "resume": resume_json_str})

    # Track cost
    usage = result.response_metadata.get("token_usage", {})
    track_llm_call(
        model="gpt-3.5-turbo",
        operation="analyze_jd_and_resume",
        input_tokens=usage.get("prompt_tokens", estimate_tokens(jd + resume_json_str)),
        output_tokens=usage.get("completion_tokens", estimate_tokens(result.content))
    )

    # Parse JSON response
    content = result.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    try:
        analysis = json.loads(content)
        logger.info(f"Analysis complete: Score={analysis.get('resume_score')}, Sections to tailor={list(analysis.get('proposed_changes', {}).keys())}")
        return analysis
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse analysis JSON: {e}")
        # Fallback structure
        return {
            "job_summary": "Unable to analyze job description",
            "resume_score": 0,
            "proposed_changes": {}
        }


async def tailor_professional_summary(
    job_summary: str,
    proposed_change: str,
    current_summary: str,
    simple_tailoring_llm
) -> str:
    """
    STEP 2a: Tailor professional summary

    Returns: Updated professional summary text
    """
    logger.info("Tailoring professional summary...")

    prompt = ChatPromptTemplate.from_messages([
        ("system", """Rewrite the professional summary to emphasize the technologies and domain mentioned in the instruction.

**CURRENT SUMMARY:**
{current_summary}

**INSTRUCTION:**
{proposed_change}

**JOB CONTEXT:**
{job_summary}

**RULES:**
1. Emphasize the specific technologies mentioned in the instruction
2. If instruction mentions a domain/focus area (e.g., "AI/ML systems", "production systems"), incorporate it naturally
3. **NEVER invent experience, companies, industries, or domains not mentioned in current summary**
4. Only emphasize what already exists - if current summary has no medical/regulated industries experience, DON'T add it
5. Reorder to put job-relevant technologies first
6. Keep years of experience and core skills accurate

**Example of what NOT to do:**
Instruction: "Emphasize TypeScript, LangChain in AI/ML systems. Highlight regulated industries."
Current: "Full-Stack Developer with 4 years building applications using React, TypeScript, Node.js"
❌ BAD: "...with proven track record in regulated industries and medical software" (FABRICATED!)
✅ GOOD: "...specializing in TypeScript backend, LangChain, and AI/ML applications using React and Node.js"

**RETURN:** Only the rewritten summary text."""),
        ("user", "Rewrite:")
    ])

    # Use GPT-3.5 for summary (simple rewrite, saves money!)
    chain = prompt | simple_tailoring_llm
    result = await chain.ainvoke({
        "job_summary": job_summary,
        "current_summary": current_summary,
        "proposed_change": proposed_change
    })

    # Track cost
    usage = result.response_metadata.get("token_usage", {})
    track_llm_call(
        model="gpt-3.5-turbo",
        operation="tailor_professional_summary",
        input_tokens=usage.get("prompt_tokens", estimate_tokens(job_summary + current_summary + proposed_change)),
        output_tokens=usage.get("completion_tokens", estimate_tokens(result.content))
    )

    new_summary = result.content.strip()
    logger.info(f"Professional summary tailored with GPT-3.5 ({len(new_summary)} chars)")
    return new_summary


async def tailor_experience(
    job_summary: str,
    proposed_change: str,
    current_experience: list
) -> list:
    """
    STEP 2b: Tailor experience section

    Returns: Updated experience array
    """
    start_time = time.time()
    logger.info(f"⏱️ [START] Tailoring experience section ({len(current_experience)} jobs)...")

    experience_str = json.dumps(current_experience, indent=2)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """Rewrite experience bullets to add technologies mentioned in the instruction to the correct bullets.

**INSTRUCTION:**
{proposed_change}

**CURRENT EXPERIENCE:**
{current_experience}

**RULES:**
1. **Read instruction carefully** - it tells you WHICH specific bullets to modify (mentions company name, specific work, or project)
2. **Only modify bullets that match the instruction context** - if instruction says "add X to TechNova's catalog work", only modify that specific bullet
3. **Leave all other bullets exactly as they are** - don't modify bullets not mentioned in instruction
4. **Clean up irrelevant keywords** - if a bullet has technologies that don't make sense (e.g., "LangChain in mobile OTA updates", "FAISS in SharePoint"), remove them
5. Integrate technologies naturally - don't just append "and X" or list at the end
6. Keep same structure: company names, titles, dates, locations, number of bullets exactly as input
7. Never invent metrics, achievements, or companies

**Example:**
Instruction: "Add LangChain and FAISS to TechNova's catalog management work. Emphasize TypeScript in workflow automation."
Current has 3 companies: TechNova, CloudMatrix, BluePeak

→ Modify TechNova's catalog bullet: add LangChain and FAISS naturally
→ Modify TechNova's workflow bullet: emphasize TypeScript
→ Leave CloudMatrix bullets unchanged (instruction doesn't mention CloudMatrix)
→ Leave BluePeak bullets unchanged (instruction doesn't mention BluePeak)
→ If CloudMatrix or BluePeak bullets have LangChain/FAISS from previous tailoring, remove them (irrelevant)

**RETURN:** Valid JSON array with same structure as input."""),
        ("user", "Rewrite:")
    ])

    # TEMPORARY: Use GPT-4 for experience (GPT-3.5 too conservative, returns unchanged)
    # TODO: Revert to GPT-3.5 after testing and prompt optimization
    from langchain_openai import ChatOpenAI
    from config.settings import settings
    experience_llm = ChatOpenAI(
        model="gpt-4",
        temperature=0.3,
        openai_api_key=settings.OPENAI_API_KEY,
        streaming=False
    )
    chain = prompt | experience_llm
    result = await chain.ainvoke({
        "job_summary": job_summary,
        "current_experience": experience_str,
        "proposed_change": proposed_change
    })

    # Track cost
    usage = result.response_metadata.get("token_usage", {})
    track_llm_call(
        model="gpt-4",  # TEMPORARY: Using GPT-4 for testing
        operation="tailor_experience",
        input_tokens=usage.get("prompt_tokens", estimate_tokens(job_summary + experience_str + proposed_change)),
        output_tokens=usage.get("completion_tokens", estimate_tokens(result.content))
    )

    content = result.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    try:
        enhanced_experience = json.loads(content)

        # Validate structure - must be array
        if not isinstance(enhanced_experience, list):
            logger.error(f"❌ Experience LLM returned wrong type: {type(enhanced_experience)}. Expected list, got: {enhanced_experience}")
            logger.error(f"LLM output was: {content[:500]}")
            return current_experience  # Fallback to original

        # Validate each job has required fields
        for i, job in enumerate(enhanced_experience):
            if not isinstance(job, dict):
                logger.error(f"❌ Job {i} is not a dict: {type(job)}. Value: {job}")
                return current_experience
            if 'company' not in job or 'bullets' not in job:
                logger.error(f"❌ Job {i} missing required fields. Has: {list(job.keys())}")
                return current_experience

        duration = time.time() - start_time
        logger.info(f"⏱️ [END] Experience tailored in {duration:.2f}s ({len(enhanced_experience)} jobs)")
        return enhanced_experience
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse experience JSON: {e}")
        logger.error(f"LLM output was: {content[:500]}")
        return current_experience  # Fallback to original


async def tailor_projects(
    job_summary: str,
    proposed_change: str,
    current_projects: list,
    complex_tailoring_llm
) -> list:
    """
    STEP 2c: Tailor projects section

    Returns: Updated projects array
    """
    start_time = time.time()
    logger.info(f"⏱️ [START] Tailoring projects section ({len(current_projects)} projects)...")

    projects_str = json.dumps(current_projects, indent=2)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """Rewrite project bullets to add technologies mentioned in the instruction to the correct projects.

**INSTRUCTION:**
{proposed_change}

**CURRENT PROJECTS:**
{current_projects}

**JOB CONTEXT:**
{job_summary}

**RULES:**
1. **Read instruction carefully** - it tells you WHICH projects/bullets to modify (mentions project name or specific feature)
2. **Only modify bullets that match the instruction** - if instruction says "add X to DocuMind's conversational interface", only modify that specific bullet
3. **Leave all other bullets exactly as they are** - don't modify bullets/projects not mentioned
4. **Add technologies where they genuinely enhance the description** - don't just insert "and X" awkwardly
5. If a technology is already implied or obvious from context, don't add it redundantly
6. Integrate naturally - don't append to end as a list
7. Keep same structure: project names, dates, number of bullets exactly as input
8. Never invent features or metrics

**Example:**
Instruction: "Highlight LangChain in DocuMind's conversational interface and RAG system"
Current has 3 projects: DocuMind, WineScout, CampusConnect

→ Modify DocuMind bullets about conversational interface and RAG: add/emphasize LangChain
→ Leave other DocuMind bullets unchanged
→ Leave WineScout unchanged (instruction doesn't mention it)
→ Leave CampusConnect unchanged (instruction doesn't mention it)

**What NOT to do:**
❌ Don't insert "and NLP" into bullets that are already clearly NLP-related (conversational AI, semantic search)
❌ Don't modify every bullet in the project if instruction mentions only specific features
❌ Don't add technologies to unrelated projects

**RETURN:** Valid JSON array with same structure as input."""),
        ("user", "Rewrite:")
    ])

    # Use GPT-4 for projects (complex task - nuanced bullet rewriting)
    chain = prompt | complex_tailoring_llm
    result = await chain.ainvoke({
        "job_summary": job_summary,
        "current_projects": projects_str,
        "proposed_change": proposed_change
    })

    # Track cost
    usage = result.response_metadata.get("token_usage", {})
    track_llm_call(
        model="gpt-3.5-turbo",
        operation="tailor_projects",
        input_tokens=usage.get("prompt_tokens", estimate_tokens(job_summary + projects_str + proposed_change)),
        output_tokens=usage.get("completion_tokens", estimate_tokens(result.content))
    )

    content = result.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    try:
        enhanced_projects = json.loads(content)

        # Validate structure - must be array
        if not isinstance(enhanced_projects, list):
            logger.error(f"❌ Projects LLM returned wrong type: {type(enhanced_projects)}. Expected list, got: {enhanced_projects}")
            logger.error(f"LLM output was: {content[:500]}")
            return current_projects  # Fallback to original

        # Validate each project has required fields
        for i, project in enumerate(enhanced_projects):
            if not isinstance(project, dict):
                logger.error(f"❌ Project {i} is not a dict: {type(project)}. Value: {project}")
                return current_projects
            if 'name' not in project or 'bullets' not in project:
                logger.error(f"❌ Project {i} missing required fields. Has: {list(project.keys())}")
                return current_projects

        duration = time.time() - start_time
        logger.info(f"⏱️ [END] Projects tailored in {duration:.2f}s ({len(enhanced_projects)} projects)")
        return enhanced_projects
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse projects JSON: {e}")
        logger.error(f"LLM output was: {content[:500]}")
        return current_projects  # Fallback to original


async def tailor_skills(
    job_summary: str,
    proposed_change: str,
    current_skills,
    simple_tailoring_llm
):
    """
    STEP 2d: Tailor skills section

    Returns: Updated skills (array format for DOCX compatibility)
    """
    # Handle both dict and array formats
    if isinstance(current_skills, list):
        # Convert array format to dict for LLM prompt
        skills_dict = {item['category']: item['skills'] for item in current_skills}
        logger.info(f"Tailoring skills section ({len(skills_dict)} categories, converted from array)...")
    else:
        skills_dict = current_skills
        logger.info(f"Tailoring skills section ({len(current_skills)} categories)...")

    skills_str = json.dumps(skills_dict, indent=2)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert resume tailoring specialist.

Your job: SUBTLY reorganize and enhance the skills section - DO NOT add unnecessary skills.

**CRITICAL RULES - READ CAREFULLY:**
1. **BE SELECTIVE** - Only add skills if they're CLEARLY needed for the job and currently missing
2. **REORDER SMARTLY** - Put most job-relevant skills first within each category
3. **NO INVENTION** - Only add skills explicitly mentioned in the job description
4. **KEEP EXISTING** - Keep all current skills unless explicitly told to remove
5. **SAME CATEGORIES** - Maintain existing category structure
6. **MINIMAL CHANGES** - If skills already cover job requirements, make NO changes

**JOB CONTEXT:**
{job_summary}

**CURRENT SKILLS:**
{current_skills}

**REQUIRED CHANGE:**
{proposed_change}

**DECISION GUIDE:**
- If current skills already mention the required technologies → REORDER ONLY
- If 1-2 critical skills are missing → ADD ONLY THOSE
- If skills section already strong → Make NO changes, return original

**INPUT STRUCTURE:**
{{
  "Programming Languages": ["Python", "JavaScript"],
  "Frameworks": ["React", "Django"],
  ...
}}

**ENHANCEMENT EXAMPLES:**

❌ BAD (adding unnecessary skills):
Job needs: Python, React
Current: {{"Programming Languages": ["Python", "JavaScript"], "Frameworks": ["React", "Django"]}}
After: {{"Programming Languages": ["Python", "JavaScript", "TypeScript", "Go"], "Frameworks": ["React", "Django", "FastAPI"]}}

✅ GOOD (already sufficient, no changes):
Job needs: Python, React
Current: {{"Programming Languages": ["Python", "JavaScript"], "Frameworks": ["React", "Django"]}}
After: {{"Programming Languages": ["Python", "JavaScript"], "Frameworks": ["React", "Django"]}}

✅ GOOD (reorder + add 1 critical missing skill):
Job needs: Python, AWS, React
Current: {{"Languages": ["JavaScript", "Python"], "Cloud": ["Azure"]}}
After: {{"Languages": ["Python", "JavaScript"], "Cloud": ["AWS", "Azure"]}}

**OUTPUT:**
Return VALID JSON object with reorganized/enhanced skills."""),
        ("user", "Reorganize the skills section:")
    ])

    # Use GPT-3.5 for skills (simple task - reordering/adding, saves money!)
    chain = prompt | simple_tailoring_llm
    result = await chain.ainvoke({
        "job_summary": job_summary,
        "current_skills": skills_str,
        "proposed_change": proposed_change
    })

    # Track cost
    usage = result.response_metadata.get("token_usage", {})
    track_llm_call(
        model="gpt-3.5-turbo",
        operation="tailor_skills",
        input_tokens=usage.get("prompt_tokens", estimate_tokens(job_summary + skills_str + proposed_change)),
        output_tokens=usage.get("completion_tokens", estimate_tokens(result.content))
    )

    content = result.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    try:
        enhanced_skills = json.loads(content)
        logger.info(f"Skills tailored ({len(enhanced_skills)} categories)")

        # Convert to array format if it's a dict (for DOCX generator compatibility)
        if isinstance(enhanced_skills, dict):
            # Convert {"Programming Languages": ["Python"]}
            # to [{"category": "Programming Languages", "skills": ["Python"]}]
            enhanced_skills_array = [
                {"category": category, "skills": skills}
                for category, skills in enhanced_skills.items()
            ]
            logger.info(f"Converted skills dict to array format ({len(enhanced_skills_array)} categories)")
            return enhanced_skills_array

        return enhanced_skills
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse skills JSON: {e}")
        return current_skills  # Fallback to original


async def tailor_generic_section(
    job_summary: str,
    proposed_change: str,
    section_name: str,
    section_content: Any,
    simple_tailoring_llm
) -> Any:
    """
    STEP 2e: Tailor any other section (education, certifications, etc.)

    Returns: Updated section content
    """
    logger.info(f"Tailoring {section_name} section...")

    content_str = json.dumps(section_content, indent=2) if not isinstance(section_content, str) else section_content

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert resume tailoring specialist.

Your job: MINIMALLY enhance this resume section - ONLY if clear improvements are needed.

**CRITICAL RULES - READ CAREFULLY:**
1. **BE CONSERVATIVE** - If content is already relevant to the job, make NO changes
2. **SAME LENGTH** - Keep approximately the same length (±10%)
3. **SAME STRUCTURE** - Maintain exact input structure (JSON stays JSON, text stays text)
4. **NO FABRICATION** - Do NOT add information that isn't in the original
5. **KEYWORDS ONLY** - Only add job-relevant keywords where they naturally fit
6. **MINIMAL CHANGES** - If section already mentions required qualifications, leave unchanged

**JOB CONTEXT:**
{job_summary}

**SECTION NAME:**
{section_name}

**CURRENT CONTENT:**
{current_content}

**REQUIRED CHANGE:**
{proposed_change}

**DECISION GUIDE:**
- If content already relevant to job → Return UNCHANGED
- If 1-2 keywords can improve relevance → Add ONLY those keywords
- If structure needs minor adjustment → Adjust minimally

**EXAMPLES:**

❌ BAD (expanding unnecessarily):
Education section: "B.S. Computer Science, Stanford, 2020"
After: "B.S. Computer Science with honors, Stanford University, 2020. Relevant coursework: Machine Learning, Data Structures, Algorithms. GPA: 3.8/4.0"

✅ GOOD (minimal or no change):
Education section: "B.S. Computer Science, Stanford, 2020"
After: "B.S. Computer Science, Stanford, 2020"

**OUTPUT:**
Return enhanced content in SAME FORMAT as input (JSON or text)."""),
        ("user", "Enhance this section:")
    ])

    # Use GPT-3.5 for generic sections (other sections like education, certifications)
    chain = prompt | simple_tailoring_llm
    result = await chain.ainvoke({
        "job_summary": job_summary,
        "section_name": section_name,
        "current_content": content_str,
        "proposed_change": proposed_change
    })

    # Track cost
    usage = result.response_metadata.get("token_usage", {})
    track_llm_call(
        model="gpt-3.5-turbo",
        operation=f"tailor_{section_name}",
        input_tokens=usage.get("prompt_tokens", estimate_tokens(job_summary + content_str + proposed_change)),
        output_tokens=usage.get("completion_tokens", estimate_tokens(result.content))
    )

    content = result.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    # Try to parse as JSON if original was JSON
    if not isinstance(section_content, str):
        try:
            enhanced_content = json.loads(content)
            logger.info(f"{section_name} tailored (JSON)")
            return enhanced_content
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse {section_name} as JSON, returning as text")
            return content
    else:
        logger.info(f"{section_name} tailored (text)")
        return content


async def execute_parallel_tailoring(
    analysis: Dict[str, Any],
    resume_json: Dict[str, Any],
    simple_tailoring_llm,
    complex_tailoring_llm
) -> Dict[str, Any]:
    """
    STEP 3: Execute parallel tailoring for all sections

    Takes analysis result and executes focused tailoring functions
    in parallel for maximum speed.

    Returns: Updated resume_json with all tailored sections
    """
    parallel_start_time = time.time()

    logger.info("🚀 Starting parallel tailoring execution...")

    proposed_changes = analysis.get("proposed_changes", {})
    job_summary = analysis.get("job_summary", "")

    # Normalize keys to lowercase (in case analysis returns capitalized keys)
    proposed_changes = {k.lower(): v for k, v in proposed_changes.items()}

    # DEBUG: Log what sections are in proposed_changes
    logger.info(f"Proposed changes sections: {list(proposed_changes.keys())}")
    for section, change in proposed_changes.items():
        logger.info(f"  - {section}: {change}")

    if not proposed_changes:
        logger.warning("No proposed changes found, returning original resume")
        return resume_json

    # Build tasks for parallel execution
    tasks = []
    section_map = {}

    # Professional Summary
    if "professional_summary" in proposed_changes:
        task = tailor_professional_summary(
            job_summary,
            proposed_changes["professional_summary"],
            resume_json.get("professional_summary", ""),
            simple_tailoring_llm
        )
        tasks.append(task)
        section_map["professional_summary"] = len(tasks) - 1

    # Experience
    if "experience" in proposed_changes:
        task = tailor_experience(
            job_summary,
            proposed_changes["experience"],
            resume_json.get("experience", [])
        )
        tasks.append(task)
        section_map["experience"] = len(tasks) - 1

    # Projects
    if "projects" in proposed_changes:
        task = tailor_projects(
            job_summary,
            proposed_changes["projects"],
            resume_json.get("projects", []),
            complex_tailoring_llm
        )
        tasks.append(task)
        section_map["projects"] = len(tasks) - 1

    # Skills
    if "skills" in proposed_changes:
        task = tailor_skills(
            job_summary,
            proposed_changes["skills"],
            resume_json.get("skills", {}),
            simple_tailoring_llm
        )
        tasks.append(task)
        section_map["skills"] = len(tasks) - 1

    # Handle custom sections (education, certifications, etc.)
    standard_sections = {"professional_summary", "experience", "projects", "skills"}
    for section_name, proposed_change in proposed_changes.items():
        if section_name not in standard_sections:
            task = tailor_generic_section(
                job_summary,
                proposed_change,
                section_name,
                resume_json.get(section_name),
                simple_tailoring_llm
            )
            tasks.append(task)
            section_map[section_name] = len(tasks) - 1

    # Execute all tasks in parallel!
    logger.info(f"⚡ Executing {len(tasks)} tailoring tasks in PARALLEL...")
    tasks_start_time = time.time()

    results = await asyncio.gather(*tasks)

    tasks_duration = time.time() - tasks_start_time
    logger.info(f"⚡ Parallel execution completed in {tasks_duration:.2f}s")

    # Update resume_json with results
    updated_resume = resume_json.copy()
    for section_name, task_index in section_map.items():
        updated_resume[section_name] = results[task_index]
        logger.info(f"✓ {section_name} updated")

    total_duration = time.time() - parallel_start_time
    logger.info(f"✅ Parallel tailoring complete! Total time: {total_duration:.2f}s")
    logger.info(f"📊 Performance: {len(tasks)} sections in {total_duration:.2f}s (avg {total_duration / len(tasks):.2f}s per section)")

    return updated_resume
