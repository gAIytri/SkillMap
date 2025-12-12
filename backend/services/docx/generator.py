"""
DOCX Generator - Main document generation functions

Contains the main entry points for generating resume and cover letter documents
"""
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from io import BytesIO
from typing import Dict, Any, List
import logging

from .config import get_default_section_order
from .utils import add_header_section, add_professional_hyperlink
from .sections import (
    add_professional_summary,
    add_education_section,
    add_experience_section,
    add_projects_section,
    add_skills_section,
    add_certifications_section,
    add_custom_text_section,
    add_custom_list_section,
    add_custom_simple_list_section
)

logger = logging.getLogger(__name__)


# ============================================================================
# MAIN RESUME GENERATION
# ============================================================================

def generate_resume_from_json(
    resume_json: Dict[str, Any],
    base_resume_docx: bytes = None,
    section_order: List[str] = None
) -> bytes:
    """
    Generate resume DOCX from JSON data programmatically

    Args:
        resume_json: Extracted resume data (matches ResumeData schema)
        base_resume_docx: Original resume DOCX as bytes (for style reference)
                         If None, creates new document with default styles
        section_order: Custom order for sections
                      Default: ['professional_summary', 'experience', 'projects',
                               'education', 'skills', 'certifications']

    Returns:
        bytes: Generated DOCX file as bytes
    """
    # Extract custom section names from resume_json
    custom_section_names = resume_json.get('section_names', {})

    # Default section names
    default_section_names = {
        'personal_info': 'PERSONAL INFORMATION',
        'professional_summary': 'PROFESSIONAL SUMMARY',
        'experience': 'EXPERIENCE',
        'projects': 'PROJECTS',
        'education': 'EDUCATION',
        'skills': 'TECHNICAL SKILLS',
        'certifications': 'CERTIFICATIONS',
    }

    # Helper function to get section name (custom or default)
    def get_section_name(key: str) -> str:
        """Get custom section name if exists, otherwise return default"""
        return custom_section_names.get(key, default_section_names.get(key, key.upper()))

    try:
        # Load base resume as style reference (or create new document)
        if base_resume_docx:
            logger.info("Loading style reference from base resume bytes")

            # Load the original document
            temp_doc = Document(BytesIO(base_resume_docx))

            # Clear all existing content
            for para in temp_doc.paragraphs[:]:
                p = para._element
                p.getparent().remove(p)

            # Save to bytes to refresh the document structure
            temp_output = BytesIO()
            temp_doc.save(temp_output)
            temp_output.seek(0)

            # Reload the cleared document (this preserves styles properly)
            doc = Document(temp_output)

            # Set ALL margins to 0.5 inch and page size to US Letter
            section = doc.sections[0]
            section.top_margin = Inches(0.5)
            section.bottom_margin = Inches(0.5)
            section.left_margin = Inches(0.5)
            section.right_margin = Inches(0.5)

            # Set page size to US Letter (8.5" × 11")
            section.page_width = Inches(8.5)
            section.page_height = Inches(11)

            # Log the margins for debugging
            logger.info(f"Document margins - Top: {section.top_margin.inches}\", Bottom: {section.bottom_margin.inches}\", Left: {section.left_margin.inches}\", Right: {section.right_margin.inches}\"")

            logger.info("Cleared existing content, preserving styles and page setup")
        else:
            logger.warning("No base resume provided - creating new document with default styles")
            logger.warning("Generated document may not have exact formatting")
            doc = Document()

            # Ensure required styles exist
            # Note: This is a fallback - results won't be as good as using original resume
            pass

        # Default section order
        if section_order is None:
            section_order = get_default_section_order()

        # Build resume programmatically
        logger.info("Building resume from JSON data...")

        # 1. Header (always first)
        personal_info = resume_json.get('personal_info', {})
        add_header_section(doc, personal_info)

        # 2. Add sections in custom order
        section_builders = {
            'professional_summary': lambda: add_professional_summary(
                doc,
                resume_json.get('professional_summary', ''),
                get_section_name('professional_summary')
            ),
            'education': lambda: add_education_section(
                doc,
                resume_json.get('education', []),
                get_section_name('education')
            ),
            'experience': lambda: add_experience_section(
                doc,
                resume_json.get('experience', []),
                get_section_name('experience')
            ),
            'projects': lambda: add_projects_section(
                doc,
                resume_json.get('projects', []),
                get_section_name('projects')
            ),
            'skills': lambda: add_skills_section(
                doc,
                resume_json.get('skills', []),
                get_section_name('skills')
            ),
            'certifications': lambda: add_certifications_section(
                doc,
                resume_json.get('certifications', []),
                get_section_name('certifications')
            ),
        }

        # Build sections in order
        for section_name in section_order:
            # Check if it's a standard section
            if section_name in section_builders:
                section_builders[section_name]()
            # Check if it's a custom section
            elif section_name.startswith('custom_'):
                custom_sections = resume_json.get('custom_sections', [])
                custom_section = next((s for s in custom_sections if s.get('id') == section_name), None)

                if custom_section:
                    section_type = custom_section.get('type')
                    section_display_name = get_section_name(section_name)

                    # Call appropriate builder based on section type
                    if section_type == 'text':
                        add_custom_text_section(doc, custom_section, section_display_name)
                    elif section_type == 'list':
                        add_custom_list_section(doc, custom_section, section_display_name)
                    elif section_type == 'simple_list':
                        add_custom_simple_list_section(doc, custom_section, section_display_name)

        # Save to bytes
        output = BytesIO()
        doc.save(output)
        output.seek(0)

        logger.info("Resume generated successfully")
        return output.read()

    except Exception as e:
        logger.error(f"Resume generation failed: {e}")
        raise Exception(f"Failed to generate resume: {str(e)}")


# ============================================================================
# COVER LETTER GENERATION
# ============================================================================

def generate_cover_letter_docx(cover_letter_text: str, resume_json: dict = None) -> bytes:
    """
    Generate a professional cover letter DOCX.
    Generates personal info header from resume_json, then adds LLM-generated body.

    Args:
        cover_letter_text: LLM-generated cover letter body (starting from date)
        resume_json: Resume JSON containing personal info with links

    Returns:
        bytes: DOCX file as bytes
    """
    doc = Document()

    # Set default font to Calibri with tight spacing
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)

    # Set paragraph spacing to 0 (tight spacing)
    paragraph_format = style.paragraph_format
    paragraph_format.space_before = Pt(0)
    paragraph_format.space_after = Pt(0)
    paragraph_format.line_spacing = 1.0  # Single line spacing

    # === STEP 1: Generate Personal Info Header from resume_json ===
    if resume_json:
        personal_info = resume_json.get('personal_info', {})

        # Name (left-aligned, regular weight, same size as everything else)
        name = personal_info.get('name', '')
        if name:
            name_para = doc.add_paragraph()
            name_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            name_run = name_para.add_run(name)
            name_run.font.name = 'Calibri'
            name_run.font.size = Pt(11)
            name_para.paragraph_format.space_after = Pt(0)

        # Location on separate line
        if personal_info.get('location'):
            loc_para = doc.add_paragraph()
            loc_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            loc_run = loc_para.add_run(personal_info['location'])
            loc_run.font.name = 'Calibri'
            loc_run.font.size = Pt(11)
            loc_para.paragraph_format.space_after = Pt(0)

        # Email on separate line
        if personal_info.get('email'):
            email_para = doc.add_paragraph()
            email_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            email_run = email_para.add_run(personal_info['email'])
            email_run.font.name = 'Calibri'
            email_run.font.size = Pt(11)
            email_para.paragraph_format.space_after = Pt(0)

        # Phone on separate line
        if personal_info.get('phone'):
            phone_para = doc.add_paragraph()
            phone_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            phone_run = phone_para.add_run(personal_info['phone'])
            phone_run.font.name = 'Calibri'
            phone_run.font.size = Pt(11)
            phone_para.paragraph_format.space_after = Pt(0)

        # Add header links (2 per row)
        header_links = personal_info.get('header_links', [])
        if header_links:
            # Process links 2 at a time
            for i in range(0, len(header_links), 2):
                links_in_row = header_links[i:i+2]

                link_para = doc.add_paragraph()
                link_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
                link_para.paragraph_format.space_after = Pt(0)

                for idx, link in enumerate(links_in_row):
                    text = link.get('text', '')
                    url = link.get('url', '')

                    if not text:
                        continue

                    # Add separator between links in the same row
                    if idx > 0:
                        sep_run = link_para.add_run(' | ')
                        sep_run.font.name = 'Calibri'
                        sep_run.font.size = Pt(11)

                    # Add hyperlink
                    if url:
                        add_professional_hyperlink(link_para, url, text, 'Calibri', 11, False)
                    else:
                        # No URL, just plain text
                        text_run = link_para.add_run(text)
                        text_run.font.name = 'Calibri'
                        text_run.font.size = Pt(11)

            # Add extra spacing after links section (before date)
            if header_links:
                link_para.paragraph_format.space_after = Pt(12)

    # === STEP 2: Add LLM-generated body (starting from date) ===
    # The cover letter text only contains: date, company info, letter body
    # Personal info header was already generated above from resume_json
    paragraphs_text = cover_letter_text.split('\n')

    for para_text in paragraphs_text:
        if not para_text.strip():
            # Empty line - add minimal spacing (6pt instead of full paragraph)
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            continue

        # Add paragraph as-is (LLM-generated body content)
        p = doc.add_paragraph(para_text)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

        # Apply Calibri font and tight spacing
        for run in p.runs:
            run.font.name = 'Calibri'
            run.font.size = Pt(11)

        # Set tight line spacing for this paragraph
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)

    # Save to BytesIO
    output = BytesIO()
    doc.save(output)
    output.seek(0)
    return output.getvalue()


# ============================================================================
# MAIN - For Testing
# ============================================================================

if __name__ == '__main__':
    """Test resume generation"""

    # Sample test data
    test_data = {
        "personal_info": {
            "name": "JOHN DOE",
            "email": "john.doe@email.com",
            "phone": "(555) 123-4567",
            "location": "San Francisco, CA",
            "linkedin": "LinkedIn",
            "github": "GitHub",
            "portfolio": "Portfolio"
        },
        "professional_summary": "Experienced Software Engineer with 5+ years of experience in full-stack development.",
        "education": [
            {
                "institution": "University of Technology",
                "location": "San Francisco, CA",
                "degree": "B.S. in Computer Science",
                "gpa": "3.8",
                "graduation_date": "May 2020"
            }
        ],
        "experience": [
            {
                "company": "Tech Company Inc.",
                "title": "Software Engineer",
                "location": "San Francisco, CA",
                "start_date": "Jan 2020",
                "end_date": "Present",
                "bullets": [
                    "Developed and maintained web applications using React and Node.js",
                    "Collaborated with cross-functional teams to deliver features"
                ]
            }
        ],
        "projects": [],
        "skills": [
            {
                "category": "Languages",
                "skills": ["JavaScript", "Python", "TypeScript", "SQL"]
            }
        ],
        "certifications": []
    }

    # Generate resume with programmatic template
    output_bytes = generate_resume_from_json(test_data)

    print(f"✅ Test successful! Generated {len(output_bytes)} bytes")
    print(f"   Using programmatic template (no base resume needed)")
