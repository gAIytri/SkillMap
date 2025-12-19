"""
Section-by-Section Tailoring Service

Enhances resume section by section with real-time progress updates.
Clean, focused approach - each section enhanced independently.
"""
import logging
import json
import asyncio
from typing import Dict, Any, AsyncGenerator
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from config.settings import Settings

logger = logging.getLogger(__name__)
settings = Settings()


class SectionBySectionTailoringService:
    """
    Async section-by-section tailoring with real-time progress streaming.

    Workflow:
    1. Parse proposal text → Identify sections to enhance
    2. For each section:
       - Stream "Editing [section]..." status
       - LLM enhances ONLY that section based on proposal instructions
       - Update resume JSON incrementally
    3. Return complete tailored JSON
    """

    def __init__(self):
        # Use GPT-4 for quality tailoring
        self.llm = ChatOpenAI(
            model="gpt-4",
            temperature=0.3,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=False  # We control our own streaming for progress
        )

        # Fast LLM for parsing
        self.fast_llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0,
            openai_api_key=settings.OPENAI_API_KEY,
            streaming=False
        )

    async def tailor_with_progress(
        self,
        proposal_text: str,
        current_resume_json: Dict[str, Any]
    ) -> AsyncGenerator[str, None]:
        """
        Tailor resume section by section based on proposal.

        Args:
            proposal_text: The generated proposal text with section-by-section instructions
            current_resume_json: Current resume JSON to be enhanced

        Yields:
            Progress messages and final result
        """
        try:
            logger.info("Starting section-by-section tailoring...")

            # Step 1: Parse proposal to extract section-specific instructions
            yield "📋 Analyzing proposed changes...\n"
            await asyncio.sleep(0.3)

            sections_to_enhance = await self._parse_proposal_sections(proposal_text)
            logger.info(f"Sections to enhance: {list(sections_to_enhance.keys())}")

            if not sections_to_enhance:
                yield "__ERROR__No sections to enhance found in proposal__END__\n"
                return

            # Step 2: Enhance each section
            for section_name, instructions in sections_to_enhance.items():
                # Stream progress
                section_display_name = section_name.replace('_', ' ').title()
                yield f"__PROGRESS__✏️ Editing {section_display_name}...__END__\n"

                try:
                    # Enhance section (focused LLM call)
                    enhanced_data = await self._enhance_section(
                        section_name=section_name,
                        current_data=current_resume_json.get(section_name),
                        enhancement_instructions=instructions,
                        full_resume_context=current_resume_json
                    )

                    # Update resume JSON incrementally
                    current_resume_json[section_name] = enhanced_data
                    logger.info(f"✅ {section_name} enhanced successfully")

                except Exception as e:
                    logger.error(f"Failed to enhance {section_name}: {e}")
                    yield f"⚠️ Skipped {section_display_name} (enhancement failed)\n"

                # Brief pause for UX
                await asyncio.sleep(0.3)

            # Step 3: Return complete tailored JSON
            yield "✅ Tailoring complete!\n"
            await asyncio.sleep(0.2)
            yield f"__RESULT__{json.dumps(current_resume_json)}__END__\n"

            logger.info("Section-by-section tailoring completed successfully")

        except Exception as e:
            logger.error(f"Tailoring failed: {e}")
            yield f"__ERROR__Tailoring failed: {str(e)}__END__\n"

    async def _parse_proposal_sections(self, proposal_text: str) -> Dict[str, str]:
        """
        Parse proposal text to extract section-specific instructions.

        Args:
            proposal_text: Raw proposal text like:
                "**Professional Summary**
                Highlight full-stack experience

                **Experience**
                Emphasize APIs and cloud

                **Skills to Add**
                - NestJS
                - Google Cloud"

        Returns:
            Dict mapping section names to instructions:
            {
                "professional_summary": "Highlight full-stack experience",
                "experience": "Emphasize APIs and cloud",
                "skills": ["NestJS", "Google Cloud"]
            }
        """
        try:
            logger.info("Parsing proposal sections...")

            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a proposal parser. Extract section-specific instructions from a resume tailoring proposal.

Map proposal sections to JSON keys:
- "Professional Summary" → professional_summary
- "Experience" → experience
- "Projects" → projects
- "Skills to Add" / "Skills" → skills
- "Education" → education

Return JSON:
{
    "professional_summary": "enhancement instruction as string",
    "experience": "enhancement instruction as string",
    "projects": "enhancement instruction as string",
    "skills": ["skill1", "skill2"] (array if it's "Skills to Add", otherwise string)
}

ONLY include sections that are mentioned in the proposal.
If a section is not mentioned, don't include it."""),
                ("user", """Parse this proposal and extract section instructions:

{proposal}

Return JSON with section mappings:""")
            ])

            chain = prompt | self.fast_llm
            result = await chain.ainvoke({"proposal": proposal_text})

            content = result.content.strip()
            if content.startswith("```json"):
                content = content.split("```json")[1].split("```")[0].strip()
            elif content.startswith("```"):
                content = content.split("```")[1].split("```")[0].strip()

            sections = json.loads(content)
            logger.info(f"Parsed {len(sections)} sections from proposal")

            return sections

        except Exception as e:
            logger.error(f"Failed to parse proposal: {e}")
            # Fallback: Try to extract manually
            return self._manual_parse_fallback(proposal_text)

    def _manual_parse_fallback(self, proposal_text: str) -> Dict[str, str]:
        """
        Fallback parser if LLM parsing fails.
        Simple regex-based extraction.
        """
        sections = {}

        # Look for **Section Name** patterns
        if "**Professional Summary**" in proposal_text:
            sections["professional_summary"] = "Enhance to match job requirements"

        if "**Experience**" in proposal_text:
            sections["experience"] = "Enhance with relevant technologies"

        if "**Projects**" in proposal_text:
            sections["projects"] = "Emphasize relevant projects"

        if "**Skills" in proposal_text:
            sections["skills"] = "Add missing skills from job description"

        logger.warning(f"Using fallback parser, extracted {len(sections)} sections")
        return sections

    async def _enhance_section(
        self,
        section_name: str,
        current_data: Any,
        enhancement_instructions: str,
        full_resume_context: Dict
    ) -> Any:
        """
        Enhance a single section based on proposal instructions.

        Args:
            section_name: "professional_summary", "experience", "projects", "skills"
            current_data: Current section data (could be dict, list, string)
            enhancement_instructions: What to do (from proposal parsing)
            full_resume_context: Full resume for reference only

        Returns:
            Enhanced section data (same structure as input)
        """
        try:
            logger.info(f"Enhancing section: {section_name}")

            # Build section-specific prompt
            if section_name == "professional_summary":
                return await self._enhance_professional_summary(
                    current_data, enhancement_instructions
                )

            elif section_name == "experience":
                return await self._enhance_experience(
                    current_data, enhancement_instructions
                )

            elif section_name == "projects":
                return await self._enhance_projects(
                    current_data, enhancement_instructions
                )

            elif section_name == "skills":
                return await self._enhance_skills(
                    current_data, enhancement_instructions
                )

            else:
                # Unknown section, return as-is
                logger.warning(f"Unknown section: {section_name}, returning unchanged")
                return current_data

        except Exception as e:
            logger.error(f"Section enhancement failed for {section_name}: {e}")
            # Return original data on failure
            return current_data

    async def _enhance_professional_summary(
        self,
        current_summary: str,
        instructions: str
    ) -> str:
        """Enhance professional summary."""

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a resume content writer. Your job is to IMPROVE the quality and wording of resume content.

CRITICAL UNDERSTANDING:
"Enhance" means: Improve the language, make it more professional and impactful
"Enhance" does NOT mean: Make it longer, add more sentences, or expand content

DEFAULT BEHAVIOR (when instructions don't mention length):
- Keep the SAME number of sentences as the original
- Keep each sentence SIMILAR length to the original
- Just improve the wording, make it clearer and more professional
- Make changes SUBTLE - don't rewrite everything, just polish it

WHEN INSTRUCTIONS EXPLICITLY MENTION LENGTH:
- If instructions say "Condense to 4 sentences" → Make it EXACTLY 4 sentences
- If instructions say "reduce/shorten" → Make it shorter than original
- If instructions say "expand/add more" → Make it longer than original
- ONLY change length when explicitly mentioned in instructions

OTHER RULES:
- Professional and technical tone
- Use third person (not "you/your")
- NO hyphens, NO emojis
- Follow the instructions PRECISELY
- Return ONLY the enhanced summary text (not JSON)"""),
            ("user", """Current professional summary:
{current}

Enhancement instructions:
{instructions}

Return the enhanced professional summary:""")
        ])

        chain = prompt | self.llm
        result = await chain.ainvoke({
            "current": current_summary,
            "instructions": instructions
        })

        return result.content.strip()

    async def _enhance_experience(
        self,
        current_experience: list,
        instructions: str
    ) -> list:
        """Enhance work experience section."""

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a senior resume expert. Enhance the experience section EXACTLY as instructed.

YOUR TASK: Read the instructions carefully and follow them PRECISELY.

BULLET COUNT INSTRUCTIONS - READ CAREFULLY:
Instructions that specify bullet count (follow EXACTLY):
- "two key points" = EXACTLY 2 bullet points per job
- "three bullet points" = EXACTLY 3 bullet points per job
- "condense to X points/bullets" = EXACTLY X bullet points per job
- "reduce bullets" = Use fewer bullets than original (but keep most important)
- "add more bullets" = Add 1-2 more bullets than original

If NO bullet count mentioned:
- Keep SAME number of bullets as original
- Just improve the wording and quality

QUALITY IMPROVEMENTS:
- Use impactful, professional language
- Weave in technologies naturally throughout each bullet
- Focus on measurable impact and outcomes
- Keep similar length unless asked to change

CRITICAL RULES:
1. Count the bullets in original → Apply instruction → Return EXACTLY that count
2. If instruction says "two", make EVERY job have EXACTLY 2 bullets
3. Maintain JSON structure: array of objects with "company", "position", "dates", "location", "bullets" array
4. NO hyphens, professional language
5. Return valid JSON only

Example:
Instruction: "Condense content to two key points"
Original: 5 bullets per job
Result: EXACTLY 2 bullets per job (most impactful information only)"""),
            ("user", """Current experience:
{current}

Enhancement instructions:
{instructions}

Return enhanced experience in JSON (follow bullet count EXACTLY):""")
        ])

        chain = prompt | self.llm
        result = await chain.ainvoke({
            "current": json.dumps(current_experience, indent=2),
            "instructions": instructions
        })

        content = result.content.strip()
        if content.startswith("```json"):
            content = content.split("```json")[1].split("```")[0].strip()
        elif content.startswith("```"):
            content = content.split("```")[1].split("```")[0].strip()

        return json.loads(content)

    async def _enhance_projects(
        self,
        current_projects: list,
        instructions: str
    ) -> list:
        """Enhance projects section."""

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a senior resume expert. Enhance the projects section EXACTLY as instructed.

YOUR TASK: Read the instructions carefully and follow them PRECISELY.

BULLET COUNT INSTRUCTIONS - READ CAREFULLY:
Instructions that specify bullet count (follow EXACTLY):
- "two key points" = EXACTLY 2 bullet points per project
- "three bullet points" = EXACTLY 3 bullet points per project
- "condense to X points/bullets" = EXACTLY X bullet points per project
- "reduce bullets" = Use fewer bullets than original (but keep most important)
- "add more bullets" = Add 1-2 more bullets than original

If NO bullet count mentioned:
- Keep SAME number of bullets as original
- Just improve the wording and quality

QUALITY IMPROVEMENTS:
- Use impactful, professional language
- Weave in relevant technologies naturally
- Focus on measurable outcomes when possible
- Keep similar length unless asked to change

CRITICAL RULES:
1. Count the bullets in original → Apply instruction → Return EXACTLY that count
2. If instruction says "two", make EVERY project have EXACTLY 2 bullets
3. Maintain JSON structure: array of objects with "name", "dates", "bullets" array
4. NO hyphens, professional language
5. Return valid JSON only

Example:
Instruction: "Condense to two key points"
Original: 5 bullets per project
Result: EXACTLY 2 bullets per project (most important information only)"""),
            ("user", """Current projects:
{current}

Enhancement instructions:
{instructions}

Return enhanced projects in JSON (follow bullet count EXACTLY):""")
        ])

        chain = prompt | self.llm
        result = await chain.ainvoke({
            "current": json.dumps(current_projects, indent=2),
            "instructions": instructions
        })

        content = result.content.strip()
        if content.startswith("```json"):
            content = content.split("```json")[1].split("```")[0].strip()
        elif content.startswith("```"):
            content = content.split("```")[1].split("```")[0].strip()

        return json.loads(content)

    async def _enhance_skills(
        self,
        current_skills: list,
        instructions: Any
    ) -> list:
        """
        Enhance skills section.

        Instructions can be:
        - String: General instruction (e.g., "Add cloud technologies")
        - List: Specific skills to add (e.g., ["NestJS", "Google Cloud"])
        """

        # If instructions is a list, it's skills to add
        if isinstance(instructions, list):
            skills_to_add = instructions
            instruction_text = f"Add these skills: {', '.join(skills_to_add)}"
        else:
            instruction_text = instructions
            skills_to_add = []

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a resume enhancement expert. Enhance the skills section.

RULES:
- Add new skills if specified
- Reorder skills to prioritize relevant ones
- Maintain EXACT same structure (array of category objects)
- Each category has "category" and "skills" array
- NO hyphens, professional language
- Return valid JSON matching input structure"""),
            ("user", """Current skills:
{current}

Enhancement instructions:
{instructions}

Return enhanced skills in JSON:""")
        ])

        chain = prompt | self.llm
        result = await chain.ainvoke({
            "current": json.dumps(current_skills, indent=2),
            "instructions": instruction_text
        })

        content = result.content.strip()
        if content.startswith("```json"):
            content = content.split("```json")[1].split("```")[0].strip()
        elif content.startswith("```"):
            content = content.split("```")[1].split("```")[0].strip()

        return json.loads(content)
