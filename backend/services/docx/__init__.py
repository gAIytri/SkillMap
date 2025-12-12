"""
DOCX Service - Modular document generation

This package provides clean, maintainable document generation functionality
split across logical modules:

- config: Styling constants and configuration
- utils: Text processing and common utilities
- sections: Resume section builders
- generator: Main generation functions

Main exports:
- generate_resume_from_json: Generate resume DOCX from JSON data
- generate_cover_letter_docx: Generate cover letter DOCX
- get_default_section_order: Get default section order
"""

from .generator import generate_resume_from_json, generate_cover_letter_docx
from .config import get_default_section_order

# Public API
__all__ = [
    'generate_resume_from_json',
    'generate_cover_letter_docx',
    'get_default_section_order',
]
