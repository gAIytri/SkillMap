"""
DOCX Utilities - Helper functions for document generation

Contains text processing, hyperlink creation, formatting utilities,
and common document elements (headers, bullets, section headers)
"""
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from typing import Dict, Any
import re
import html

from .config import SECTION_SPACING_BEFORE, SECTION_SPACING_AFTER


def sanitize_text(text: str) -> str:
    """
    Remove invalid XML characters and normalize special Unicode characters.

    Args:
        text: Input text that may contain invalid characters

    Returns:
        Sanitized text safe for XML/DOCX with normalized characters
    """
    if not text:
        return ""

    # Decode HTML entities first
    text = html.unescape(text)

    # Normalize common Unicode characters to ASCII equivalents
    replacements = {
        # Quotes
        '\u2018': "'", '\u2019': "'", '\u201C': '"', '\u201D': '"',
        '\u2033': '"', '\u2032': "'",
        # Dashes
        '\u2013': '-', '\u2014': '-', '\u2212': '-',
        # Spaces
        '\u00A0': ' ', '\u2009': ' ', '\u200B': '',
        # Ellipsis
        '\u2026': '...',
        # Ampersand variants
        '\uFF06': '&', '\uFE60': '&',
    }

    for old_char, new_char in replacements.items():
        text = text.replace(old_char, new_char)

    # Remove control characters (except newline, carriage return, tab)
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', text)

    return text


def add_hyperlink(
    paragraph,
    text: str,
    url: str,
    size: int = 10,
    color: RGBColor = None,
    font_name: str = 'Calibri',
    underline: bool = False
):
    """
    Add a clickable hyperlink to a paragraph (unified version).

    Args:
        paragraph: Paragraph object
        text: Display text
        url: URL to link to
        size: Font size in points (default: 10)
        color: Font color as RGBColor or tuple (r, g, b). None = black
        font_name: Font name (default: 'Calibri')
        underline: Whether to underline the link (default: False)

    Returns:
        The hyperlink element
    """
    part = paragraph.part
    r_id = part.relate_to(
        url,
        'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
        is_external=True
    )

    # Create hyperlink element
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id)

    # Create run with properties
    new_run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')

    # Font name
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)
    rPr.append(rFonts)

    # Font size
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), str(size * 2))  # Word uses half-points
    rPr.append(sz)

    # Color (default to black if not specified)
    c = OxmlElement('w:color')
    if color:
        # Handle both tuple and RGBColor
        if isinstance(color, tuple):
            c.set(qn('w:val'), '%02x%02x%02x' % color)
        else:
            c.set(qn('w:val'), '%02x%02x%02x' % (color[0], color[1], color[2]))
    else:
        c.set(qn('w:val'), '000000')  # Black
    rPr.append(c)

    # Underline
    if not underline:
        u = OxmlElement('w:u')
        u.set(qn('w:val'), 'none')
        rPr.append(u)

    new_run.append(rPr)

    # Add text
    text_elem = OxmlElement('w:t')
    text_elem.text = text
    new_run.append(text_elem)

    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)

    return hyperlink


# Alias for backward compatibility
def add_professional_hyperlink(paragraph, url, text, font_name='Calibri', font_size=11, underline=False):
    """
    Add a professional hyperlink (alias for add_hyperlink with specific defaults).

    This is kept for backward compatibility with cover letter generation.
    """
    return add_hyperlink(paragraph, text, url, size=font_size, font_name=font_name, underline=underline)


def add_bullet_paragraph(doc: Document, text: str, font_size: int = 10):
    """
    Add a bulleted paragraph with perfect multi-line alignment.

    Args:
        doc: Document object
        text: Bullet text
        font_size: Font size in points (default: 10)

    Returns:
        The created paragraph

    Technical Details:
        Uses hanging indent to align multi-line bullets perfectly.
        Bullet character "•" sits at 0.11", all text aligns at 0.20".
    """
    para = doc.add_paragraph()

    # Strip whitespace and sanitize
    clean_text = sanitize_text(text).strip()

    # Add bullet with exactly one space
    run = para.add_run(f"• {clean_text}")
    run.font.size = Pt(font_size)
    run.font.name = 'Calibri'

    # Hanging indent for perfect alignment
    para.paragraph_format.left_indent = Inches(0.09)
    para.paragraph_format.first_line_indent = Inches(-0.09)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # No extra spacing
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.space_after = Pt(0)
    para.paragraph_format.line_spacing = 1.0

    return para


def add_header_section(doc: Document, personal_info: Dict[str, Any]):
    """
    Add header section with name, role, and contact info.

    Format:
        NAME (centered, 18pt, bold)
        Current Role | location | email | phone (centered, 10pt)
        LinkedIn | GitHub | Portfolio (centered, 10pt, blue links if 3+ links)

    Args:
        doc: Document object
        personal_info: Dictionary with personal information
    """
    # Name paragraph
    name_para = doc.add_paragraph()
    name_run = name_para.add_run(sanitize_text(personal_info.get('name', '')))
    name_run.font.size = Pt(18)
    name_run.font.bold = True
    name_run.font.name = 'Calibri'
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_para.paragraph_format.space_before = Pt(0)
    name_para.paragraph_format.space_after = Pt(2)
    name_para.paragraph_format.line_spacing = Pt(18)
    name_para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY

    # Contact info paragraph
    contact_parts = []

    # Add current_role first if present
    if personal_info.get('current_role', '').strip():
        contact_parts.append(personal_info['current_role'].strip())

    for key in ['location', 'email', 'phone']:
        if personal_info.get(key, '').strip():
            contact_parts.append(personal_info[key].strip())

    header_links = personal_info.get('header_links', [])
    links_on_same_line = len(header_links) <= 2

    if contact_parts or header_links:
        contact_para = doc.add_paragraph()
        contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        contact_para.paragraph_format.space_before = Pt(0)
        contact_para.paragraph_format.space_after = Pt(4)
        contact_para.paragraph_format.line_spacing = Pt(11)
        contact_para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY

        # Add contact info
        if contact_parts:
            run = contact_para.add_run(' | '.join(contact_parts))
            run.font.size = Pt(10)
            run.font.name = 'Calibri'

        # Add links
        if header_links:
            if not links_on_same_line:
                contact_para.add_run('\n')

            for idx, link in enumerate(header_links):
                text = link.get('text', '')
                url = link.get('url')

                if not text:
                    continue

                # Add separator
                if idx > 0 or (links_on_same_line and contact_parts):
                    sep = contact_para.add_run(' | ')
                    sep.font.size = Pt(10)
                    sep.font.name = 'Calibri'

                # Add hyperlink or plain text
                if url:
                    add_hyperlink(contact_para, text, url, size=10, color=RGBColor(0, 0, 0))
                else:
                    run = contact_para.add_run(text)
                    run.font.size = Pt(10)
                    run.font.name = 'Calibri'
                    run.font.color.rgb = RGBColor(0, 0, 0)


def add_section_header(doc: Document, title: str, keep_with_next: bool = False):
    """
    Add section header with underline (e.g., PROFESSIONAL SUMMARY).

    Args:
        doc: Document object
        title: Section title text
        keep_with_next: If True, keeps header with next paragraph (unused, kept for compatibility)

    Returns:
        The created paragraph
    """
    para = doc.add_paragraph()

    # Add title
    run = para.add_run(title)
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.name = 'Calibri'

    # Reset indents
    para.paragraph_format.left_indent = Inches(0)
    para.paragraph_format.first_line_indent = Inches(0)

    # Spacing
    para.paragraph_format.space_before = Pt(SECTION_SPACING_BEFORE)
    para.paragraph_format.space_after = Pt(SECTION_SPACING_AFTER)
    para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    # Add bottom border (underline)
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '0')
    bottom.set(qn('w:color'), 'auto')
    pBdr.append(bottom)
    pPr.append(pBdr)

    # Force full width
    ind = OxmlElement('w:ind')
    ind.set(qn('w:left'), '0')
    ind.set(qn('w:right'), '0')
    pPr.append(ind)

    return para
