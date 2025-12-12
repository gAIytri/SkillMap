"""
DOCX Configuration - Styling constants and defaults

Contains all style definitions, spacing configurations, and default section orders
"""
from docx.enum.text import WD_ALIGN_PARAGRAPH
from typing import List

# ============================================================================
# STYLE CONFIGURATION
# ============================================================================

# Global spacing configuration (in Pt)
SECTION_SPACING_BEFORE = 5  # Space before each section header
SECTION_SPACING_AFTER = 2   # Space after each section header

STYLES = {
    'contact': {
        'style': 'Normal',
        'alignment': WD_ALIGN_PARAGRAPH.CENTER,
        'font_size': 10,
    },
    'section_header': {
        'style': 'Heading 1',
        'underline': True,
    },
    'job_header': {
        'style': 'Heading 2',
    },
    'bullet': {
        'style': 'List Paragraph',
        'font_size': 10,
    },
    'normal': {
        'style': 'Normal',
        'font_size': 10,
    },
    'education_school': {
        'style': 'Normal',
        'font_size': 10,
        'bold': True,
        'alignment': WD_ALIGN_PARAGRAPH.JUSTIFY,
    },
    'education_degree': {
        'style': 'Normal',
        'font_size': 10,
        'italic': True,
        'alignment': WD_ALIGN_PARAGRAPH.LEFT,
    },
}


def get_default_section_order() -> List[str]:
    """
    Get default section order for resume generation.

    Returns:
        List of section names in default order
    """
    return [
        'personal_info',
        'professional_summary',
        'experience',
        'projects',
        'education',
        'skills',
        'certifications'
    ]
