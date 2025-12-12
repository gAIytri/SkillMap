"""
DOCX Sections - Resume section builders

Contains specialized functions for building each resume section
(professional summary, experience, projects, education, skills, certifications, custom sections)
"""
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from typing import Dict, Any, List

from .utils import sanitize_text, add_bullet_paragraph, add_section_header


# ============================================================================
# STANDARD SECTION BUILDERS
# ============================================================================

def add_professional_summary(doc: Document, summary: str, section_name: str = 'PROFESSIONAL SUMMARY'):
    """Add professional summary section"""
    if not summary:
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    summary_para = doc.add_paragraph(sanitize_text(summary))
    summary_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY  # JUSTIFY aligned (both left and right edges)
    summary_para.paragraph_format.left_indent = Inches(0)
    summary_para.paragraph_format.first_line_indent = Inches(0)
    summary_para.paragraph_format.space_before = Pt(0)  # NO gap after underline
    summary_para.paragraph_format.space_after = Pt(0)
    summary_para.paragraph_format.line_spacing = 1.0  # Single line spacing
    # Pagination controls removed - allow natural page breaks
    # summary_para.paragraph_format.keep_together = True
    if summary_para.runs:
        summary_para.runs[0].font.size = Pt(10)
        summary_para.runs[0].font.name = 'Calibri'


def add_education_section(doc: Document, education: List[Dict[str, Any]], section_name: str = 'EDUCATION'):
    """
    Add education section

    Format:
    EDUCATION (Heading 1, underlined)
    Institution, Location (Normal, 10pt, bold)
    Degree – GPA: X.X/Y (optional /Y)    Date (Normal, 10pt, italic, right-aligned)

    Pagination: Entire section stays together (education is typically short)
    """
    if not education:
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    for edu in education:
        # School name and location (bold) with date on same line
        school_parts = [edu.get('institution', '')]
        if edu.get('location'):
            school_parts.append(edu['location'])

        school_para = doc.add_paragraph(style='Normal')
        school_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        # Explicitly set indents to 0 to align with section header
        school_para.paragraph_format.left_indent = Pt(1)
        school_para.paragraph_format.first_line_indent = Inches(0)
        school_para.paragraph_format.space_before = Pt(0)
        school_para.paragraph_format.space_after = Pt(0)
        school_para.paragraph_format.line_spacing = 1.0  # Single line spacing
        # Pagination controls removed - allow natural page breaks
        # school_para.paragraph_format.keep_with_next = True
        # school_para.paragraph_format.keep_together = True

        # Add school name and location (bold)
        school_run = school_para.add_run(', '.join(school_parts))
        school_run.font.name = 'Calibri'
        school_run.font.bold = True
        school_run.font.size = Pt(10)

        # Add date on right side with tab (SAME line as school, at underline end)
        if edu.get('graduation_date'):
            tab_stops = school_para.paragraph_format.tab_stops
            tab_stops.add_tab_stop(Inches(7.5), alignment=WD_ALIGN_PARAGRAPH.RIGHT)

            # Add tab and date (bold to match original resume)
            date_run = school_para.add_run(f"\t{edu['graduation_date']}")
            date_run.font.name = 'Calibri'
            date_run.font.bold = True
            date_run.font.size = Pt(10)

        # Degree line (italic) - NO date on this line
        degree_parts = [edu.get('degree', '')]
        if edu.get('gpa'):
            gpa_text = edu['gpa']
            # Add "out of" if provided (e.g., "3.5/4")
            if edu.get('gpa_out_of'):
                gpa_text = f"{gpa_text}/{edu['gpa_out_of']}"
            degree_parts.append(f"– GPA: {gpa_text}")

        degree_para = doc.add_paragraph(style='Normal')
        degree_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        # Explicitly set indents to 0 to align with section header
        degree_para.paragraph_format.left_indent = Inches(0)
        degree_para.paragraph_format.first_line_indent = Inches(0)
        degree_para.paragraph_format.space_before = Pt(0)
        degree_para.paragraph_format.space_after = Pt(0)
        degree_para.paragraph_format.line_spacing = 1.0  # Single line spacing
        # Pagination controls removed - allow natural page breaks
        # degree_para.paragraph_format.keep_together = True

        # Add degree text (italic, no date)
        degree_run = degree_para.add_run(' '.join(degree_parts))
        degree_run.font.name = 'Calibri'
        degree_run.font.italic = True
        degree_run.font.size = Pt(10)


def add_experience_section(doc: Document, experience: List[Dict[str, Any]], section_name: str = 'EXPERIENCE'):
    """
    Add experience section

    Format:
    EXPERIENCE (Heading 1, underlined)
    Company Name                         Start – End (bold, 11pt, date right-aligned)
    Role, Location (normal weight, 10pt, black, closer spacing)
    • Bullet 1 (List Paragraph, 10pt)
    • Bullet 2

    Pagination: Each individual job entry stays together (header + bullets),
    but section can span multiple pages
    """
    if not experience:
        return

    # Don't use keep_with_next here - allow section to span pages
    add_section_header(doc, section_name, keep_with_next=False)

    for idx, exp in enumerate(experience):
        # Job header (Company name + dates)
        company = exp.get('company', '')
        title = exp.get('title', '')
        location = exp.get('location', '')
        start_date = exp.get('start_date', '')
        currently_working = exp.get('currently_working', False)
        end_date = 'Present' if currently_working else exp.get('end_date', '')

        # Line 1: Company Name (bold) + Dates (right-aligned, bold)
        company_para = doc.add_paragraph()

        # Explicitly set indents to 0 to align with section header
        company_para.paragraph_format.left_indent = Pt(1)
        company_para.paragraph_format.first_line_indent = Inches(0)
        # First item: minimal gap after section underline. Subsequent items: add spacing
        company_para.paragraph_format.space_before = Pt(2) if idx == 0 else Pt(6)
        company_para.paragraph_format.space_after = Pt(0)  # NO gap after company line
        company_para.paragraph_format.line_spacing = Pt(11)  # Tight exact spacing for 11pt font
        company_para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        # Pagination controls removed - allow natural page breaks
        # company_para.paragraph_format.keep_with_next = True
        # company_para.paragraph_format.keep_together = True

        if company:
            # Add company name (bold, 11pt)
            company_run = company_para.add_run(company)
            company_run.font.bold = True
            company_run.font.size = Pt(11)
            company_run.font.name = 'Calibri'

            # Add dates on right side (bold, 11pt)
            if start_date:
                tab_stops = company_para.paragraph_format.tab_stops
                tab_stops.add_tab_stop(Inches(7.5), alignment=WD_ALIGN_PARAGRAPH.RIGHT)

                # Show date range if end_date exists, otherwise just start_date
                date_text = f"{start_date} – {end_date}" if end_date else start_date
                date_run = company_para.add_run(f"\t{date_text}")
                date_run.font.bold = True
                date_run.font.size = Pt(11)
                date_run.font.name = 'Calibri'

        # Line 2: Role, Location (light weight, 10pt, very close to company line)
        role_para = doc.add_paragraph()

        # Explicitly set indents to 0 to align with section header
        role_para.paragraph_format.left_indent = Pt(1)
        role_para.paragraph_format.first_line_indent = Inches(0)
        # EXTREMELY tight spacing - minimal gap between company and role line
        role_para.paragraph_format.space_before = Pt(0)  # Zero spacing to keep very close to company above
        role_para.paragraph_format.space_after = Pt(2)  # Small gap after role line before bullets
        role_para.paragraph_format.line_spacing = Pt(10)  # Exact line height for 10pt font
        role_para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        # Pagination controls removed - allow natural page breaks
        # role_para.paragraph_format.keep_with_next = True
        # role_para.paragraph_format.keep_together = True

        # Build role and location text
        role_parts = []
        if title:
            role_parts.append(title)
        if location:
            role_parts.append(location)

        if role_parts:
            role_text = ', '.join(role_parts)
            role_run = role_para.add_run(role_text)
            role_run.font.bold = False  # Normal weight (not bold)
            role_run.font.size = Pt(10)
            role_run.font.name = 'Calibri'
            role_run.font.color.rgb = RGBColor(0, 0, 0)  # Normal black color (not gray)

        # Bullets (List Paragraph, 10pt)
        bullets = exp.get('bullets', [])
        for i, bullet in enumerate(bullets):
            # Keep all bullets together with the job header
            # Set keep_with_next=True on all bullets except the last one
            is_last_bullet = (i == len(bullets) - 1)
            is_first_bullet = (i == 0)

            bullet_para = add_bullet_paragraph(doc, bullet, font_size=10)

            # Add extra space before FIRST bullet only (after role line)
            if is_first_bullet:
                bullet_para.paragraph_format.space_before = Pt(3)

            # Pagination controls removed - allow natural page breaks
            # if not is_last_bullet:
            #     bullet_para.paragraph_format.keep_with_next = True


def add_projects_section(doc: Document, projects: List[Dict[str, Any]], section_name: str = 'PROJECTS'):
    """
    Add projects section

    Format:
    PROJECTS (Heading 1, underlined)
    Project Name – Technologies    Date (Heading 2)
    • Description bullet 1 (List Paragraph, 10pt)
    • Description bullet 2

    Pagination: Each individual project entry stays together (header + bullets),
    but section can span multiple pages
    """
    if not projects:
        return

    # Don't use keep_with_next here - allow section to span pages
    add_section_header(doc, section_name, keep_with_next=False)

    for idx, project in enumerate(projects):
        # Project header (similar to experience: name + date on line 1, technologies on line 2)
        name = project.get('name', '')
        technologies = project.get('technologies', [])
        link = project.get('link', '')
        start_date = project.get('start_date', '')
        end_date = project.get('end_date', '')

        # Build tech string first to determine spacing
        tech_str = ''
        if technologies:
            if isinstance(technologies, list):
                tech_str = ', '.join(technologies)
            else:
                tech_str = str(technologies)

        # Line 1: Project Name (bold) + Date (right-aligned)
        project_para = doc.add_paragraph()

        # Explicitly set indents to 0 to align with section header
        project_para.paragraph_format.left_indent = Pt(1)
        project_para.paragraph_format.first_line_indent = Inches(0)
        # First item: minimal gap after section underline. Subsequent items: add spacing
        project_para.paragraph_format.space_before = Pt(2) if idx == 0 else Pt(6)
        # If no technologies, add MORE spacing after project name (bullets have 0 space_before). Otherwise, no gap (tech line will be tight)
        project_para.paragraph_format.space_after = Pt(2) if not tech_str else Pt(0)
        project_para.paragraph_format.line_spacing = Pt(11)  # Tight exact spacing for 11pt font
        project_para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        # Pagination controls removed - allow natural page breaks
        # project_para.paragraph_format.keep_with_next = True
        # project_para.paragraph_format.keep_together = True

        if name:
            # Add project name (bold, 11pt)
            project_run = project_para.add_run(sanitize_text(name))
            project_run.font.bold = True
            project_run.font.size = Pt(11)
            project_run.font.name = 'Calibri'

            # Add dates on right side (bold, 11pt) - same format as experience
            if start_date:
                tab_stops = project_para.paragraph_format.tab_stops
                tab_stops.add_tab_stop(Inches(7.5), alignment=WD_ALIGN_PARAGRAPH.RIGHT)

                # Show date range if end_date exists, otherwise just start_date
                date_text = f"{start_date} – {end_date}" if end_date else start_date
                date_run = project_para.add_run(f"\t{date_text}")
                date_run.font.bold = True
                date_run.font.size = Pt(11)
                date_run.font.name = 'Calibri'

        # Line 2: Technologies (light weight, 10pt, very close to project name line)
        if tech_str:
            tech_para = doc.add_paragraph()

            # Explicitly set indents to 0 to align with section header
            tech_para.paragraph_format.left_indent = Pt(1)
            tech_para.paragraph_format.first_line_indent = Inches(0)
            # EXTREMELY tight spacing - minimal gap between project name and tech line
            tech_para.paragraph_format.space_before = Pt(0)  # Zero spacing to keep very close to project name above
            tech_para.paragraph_format.space_after = Pt(2)  # Small gap after tech line before bullets
            tech_para.paragraph_format.line_spacing = Pt(10)  # Exact line height for 10pt font
            tech_para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            # Pagination controls removed - allow natural page breaks
            # tech_para.paragraph_format.keep_with_next = True
            # tech_para.paragraph_format.keep_together = True

            # Add technologies text (normal weight, 10pt)
            tech_run = tech_para.add_run(sanitize_text(tech_str))
            tech_run.font.bold = False
            tech_run.font.size = Pt(10)
            tech_run.font.name = 'Calibri'

        # Get bullets from either bullets array or description string (backward compatibility)
        bullets = project.get('bullets', [])
        description = project.get('description', '')

        # Collect all bullet points
        all_bullets = []
        if bullets and isinstance(bullets, list) and len(bullets) > 0:
            # Use bullets array directly (new format)
            all_bullets = [str(b).strip() for b in bullets if str(b).strip()]
        elif description and isinstance(description, str):
            # Fall back to description string (old format) - split by newlines
            all_bullets = [line.strip() for line in description.split('\n') if line.strip()]

        # Add bullets with keep_with_next to keep project entry together
        for i, bullet in enumerate(all_bullets):
            is_first_bullet = (i == 0)
            is_last_bullet = (i == len(all_bullets) - 1)
            bullet_para = add_bullet_paragraph(doc, bullet, font_size=10)

            # If this is the first bullet AND there are no technologies, add spacing before it
            if is_first_bullet and not tech_str:
                bullet_para.paragraph_format.space_before = Pt(2)

            # Pagination controls removed - allow natural page breaks
            # if not is_last_bullet:
            #     bullet_para.paragraph_format.keep_with_next = True


def add_skills_section(doc: Document, skills: List[Dict[str, Any]], section_name: str = 'TECHNICAL SKILLS'):
    """
    Add technical skills section

    Format:
    TECHNICAL SKILLS (Heading 1, underlined)
    Category: skill1, skill2, skill3 (Normal, 10pt, bold category)

    Pagination: Entire section stays together (skills are typically short)
    """
    if not skills:
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    # Handle both dict and array formats
    skills_array = skills
    if isinstance(skills, dict):
        # Convert dict format to array format
        skills_array = [
            {"category": category, "skills": skill_list}
            for category, skill_list in skills.items()
        ]

    for skill_cat in skills_array:
        # Handle both string and dict formats
        if isinstance(skill_cat, str):
            # Skip if it's just a string (malformed data)
            continue

        category = skill_cat.get('category', '')
        skill_items = skill_cat.get('skills', [])

        if category and skill_items:
            skill_para = doc.add_paragraph(style='Normal')
            skill_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY  # JUSTIFY alignment
            # Explicitly set indents to 0 to align with section header
            skill_para.paragraph_format.left_indent = Pt(1)
            skill_para.paragraph_format.first_line_indent = Inches(0)
            skill_para.paragraph_format.space_before = Pt(0)
            skill_para.paragraph_format.space_after = Pt(0)
            skill_para.paragraph_format.line_spacing = 1.0  # Single line spacing
            # Pagination controls removed - allow natural page breaks
            # skill_para.paragraph_format.keep_with_next = True
            # skill_para.paragraph_format.keep_together = True

            # Category (bold)
            cat_run = skill_para.add_run(f"{category}: ")
            cat_run.font.name = 'Calibri'
            cat_run.font.bold = True
            cat_run.font.size = Pt(10)

            # Skills (normal)
            skills_text = ', '.join(skill_items) if isinstance(skill_items, list) else str(skill_items)
            items_run = skill_para.add_run(skills_text)
            items_run.font.name = 'Calibri'
            items_run.font.size = Pt(10)


def add_certifications_section(doc: Document, certifications: List[str], section_name: str = 'CERTIFICATIONS'):
    """
    Add certifications section

    Format:
    CERTIFICATIONS (Heading 1, underlined)
    • Certification 1 (List Paragraph, 10pt)
    • Certification 2

    Pagination: Entire section stays together (certifications are typically short)
    """
    if not certifications:
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    for cert in certifications:
        add_bullet_paragraph(doc, cert, font_size=10)


# ============================================================================
# CUSTOM SECTIONS BUILDERS
# ============================================================================

def add_custom_text_section(doc: Document, section_data: Dict[str, Any], section_name: str):
    """
    Add custom text section

    Args:
        doc: Document object
        section_data: Custom section data with 'content' field
        section_name: Display name for the section
    """
    if not section_data or not section_data.get('content'):
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    # Add content paragraph
    content = section_data.get('content', '')
    para = doc.add_paragraph(sanitize_text(content))
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    para.paragraph_format.left_indent = Inches(0)
    para.paragraph_format.first_line_indent = Inches(0)
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.space_after = Pt(0)
    para.paragraph_format.line_spacing = 1.0
    # Pagination controls removed - allow natural page breaks
    # para.paragraph_format.keep_together = True
    if para.runs:
        para.runs[0].font.size = Pt(10)
        para.runs[0].font.name = 'Calibri'


def add_custom_list_section(doc: Document, section_data: Dict[str, Any], section_name: str):
    """
    Add custom list section with items containing title, subtitle, description, and bullets

    Args:
        doc: Document object
        section_data: Custom section data with 'items' field
        section_name: Display name for the section
    """
    items = section_data.get('items', [])
    if not items:
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    for i, item in enumerate(items):
        title = item.get('title', '')
        subtitle = item.get('subtitle', '')
        description = item.get('description', '')
        bullets = item.get('bullets', [])

        # Add title and subtitle row (similar to experience)
        if title or subtitle:
            row_para = doc.add_paragraph()
            row_para.paragraph_format.space_before = Pt(0)
            row_para.paragraph_format.space_after = Pt(0)
            # Pagination controls removed - allow natural page breaks
            # row_para.paragraph_format.keep_with_next = True
            # row_para.paragraph_format.keep_together = True

            # Title (bold, left-aligned)
            if title:
                title_run = row_para.add_run(sanitize_text(title))
                title_run.font.size = Pt(10)
                title_run.font.name = 'Calibri'
                title_run.font.bold = True

            # Subtitle (bold, right-aligned via tab - like dates in other sections)
            if subtitle:
                if title:
                    row_para.add_run('\t')  # Tab to push subtitle to right
                subtitle_run = row_para.add_run(sanitize_text(subtitle))
                subtitle_run.font.size = Pt(10)
                subtitle_run.font.name = 'Calibri'
                subtitle_run.font.bold = True

            # Set tab stop for right alignment (match position of dates in other sections)
            if title and subtitle:
                tab_stops = row_para.paragraph_format.tab_stops
                tab_stops.add_tab_stop(Inches(7.5), WD_TAB_ALIGNMENT.RIGHT)

        # Add description if present
        if description:
            desc_para = doc.add_paragraph(sanitize_text(description))
            desc_para.paragraph_format.space_before = Pt(0)
            desc_para.paragraph_format.space_after = Pt(2)
            desc_para.paragraph_format.keep_together = True
            if desc_para.runs:
                desc_para.runs[0].font.size = Pt(10)
                desc_para.runs[0].font.name = 'Calibri'

        # Add bullets if present
        if bullets:
            for bullet in bullets:
                if bullet and bullet.strip():
                    add_bullet_paragraph(doc, bullet, font_size=10)

        # Add spacing between items (except after last item)
        if i < len(items) - 1:
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(4)
            spacer.paragraph_format.space_after = Pt(0)


def add_custom_simple_list_section(doc: Document, section_data: Dict[str, Any], section_name: str):
    """
    Add custom simple list section (just bullet points)

    Args:
        doc: Document object
        section_data: Custom section data with 'items' field (array of strings)
        section_name: Display name for the section
    """
    items = section_data.get('items', [])
    if not items:
        return

    # Section header - allow natural page breaks
    add_section_header(doc, section_name, keep_with_next=False)

    # Add each item as a bullet point
    for item in items:
        if item and item.strip():
            add_bullet_paragraph(doc, item, font_size=10)
