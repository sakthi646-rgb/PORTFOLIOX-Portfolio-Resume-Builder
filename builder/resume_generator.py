"""
ReportLab A4 PDF Resume Generator for PORTFOLIOX.

Supports four distinct layouts:
- ats-friendly: Single-column ATS-optimized clean structure
- modern-professional: Clean accent header and structured skill grid
- creative-resume: Bold colored header banner with callout styling
- executive-resume: Classic serif-inspired formal executive hierarchy
"""

import io
import os
from html import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _register_unicode_fonts():
    """Register bundled Bitstream Vera TrueType fonts for full Unicode & PDF embedding."""
    fonts_dir = os.path.join(os.path.dirname(reportlab.__file__), 'fonts')
    vera = os.path.join(fonts_dir, 'Vera.ttf')
    vera_bd = os.path.join(fonts_dir, 'VeraBd.ttf')
    vera_it = os.path.join(fonts_dir, 'VeraIt.ttf')
    vera_bi = os.path.join(fonts_dir, 'VeraBI.ttf')

    if all(os.path.exists(p) for p in (vera, vera_bd, vera_it, vera_bi)):
        if 'Vera' not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont('Vera', vera))
            pdfmetrics.registerFont(TTFont('Vera-Bold', vera_bd))
            pdfmetrics.registerFont(TTFont('Vera-Italic', vera_it))
            pdfmetrics.registerFont(TTFont('Vera-BoldItalic', vera_bi))
            registerFontFamily(
                'Vera',
                normal='Vera',
                bold='Vera-Bold',
                italic='Vera-Italic',
                boldItalic='Vera-BoldItalic',
            )
        return 'Vera', 'Vera-Bold', 'Vera-Italic'
    return 'Helvetica', 'Helvetica-Bold', 'Helvetica-Oblique'


def _safe_hex_color(hex_str: str, fallback: str = '#1E293B') -> colors.Color:
    try:
        return colors.HexColor(hex_str or fallback)
    except Exception:
        return colors.HexColor(fallback)


def _format_link(url: str, label: str, link_color: str = '#2563EB') -> str:
    if not url:
        return ''
    safe_url = escape(url, quote=True)
    safe_label = escape(label)
    return f'<a href="{safe_url}" color="{link_color}"><u>{safe_label}</u></a>'


def generate_resume_pdf_bytes(resume) -> bytes:
    """
    Generate an A4 PDF byte payload for the given Resume instance.
    Populates directly from resume.portfolio and its related database records.
    """
    portfolio = resume.portfolio
    template_id = resume.selected_template or 'ats-friendly'
    included = resume.get_included_sections()

    font_regular, font_bold, font_italic = _register_unicode_fonts()

    if template_id == 'ats-friendly':
        accent = colors.HexColor('#111827')
        link_hex = '#1D4ED8'
    elif template_id == 'executive-resume':
        accent = _safe_hex_color(resume.accent_color, '#1E3A8A')
        link_hex = '#1E3A8A'
    elif template_id == 'creative-resume':
        accent = _safe_hex_color(resume.accent_color, '#7C3AED')
        link_hex = '#7C3AED'
    else:
        accent = _safe_hex_color(resume.accent_color, '#0F172A')
        link_hex = '#0284C7'

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f'{portfolio.full_name} - {resume.title}',
        author=portfolio.full_name,
    )

    base = getSampleStyleSheet()
    name_style = ParagraphStyle(
        'ResumeName',
        parent=base['Normal'],
        fontName=font_bold,
        fontSize=20 if template_id != 'creative-resume' else 21,
        leading=24,
        textColor=colors.white if template_id == 'creative-resume' else accent,
        alignment=TA_LEFT,
        spaceAfter=2,
    )
    role_style = ParagraphStyle(
        'ResumeRole',
        parent=base['Normal'],
        fontName=font_regular,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#E2E8F0') if template_id == 'creative-resume' else colors.HexColor('#475569'),
        spaceAfter=4,
    )
    contact_style = ParagraphStyle(
        'ResumeContact',
        parent=base['Normal'],
        fontName=font_regular,
        fontSize=8.8,
        leading=12,
        textColor=colors.HexColor('#F1F5F9') if template_id == 'creative-resume' else colors.HexColor('#334155'),
    )
    section_heading_style = ParagraphStyle(
        'SectionHeading',
        parent=base['Normal'],
        fontName=font_bold,
        fontSize=11,
        leading=14,
        textColor=accent,
        spaceBefore=9,
        spaceAfter=3,
    )
    item_title_style = ParagraphStyle(
        'ItemTitle',
        parent=base['Normal'],
        fontName=font_bold,
        fontSize=9.8,
        leading=13,
        textColor=colors.HexColor('#0F172A'),
        spaceBefore=3,
        spaceAfter=1,
    )
    item_meta_style = ParagraphStyle(
        'ItemMeta',
        parent=base['Normal'],
        fontName=font_italic,
        fontSize=8.8,
        leading=12,
        textColor=colors.HexColor('#475569'),
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        'ResumeBody',
        parent=base['Normal'],
        fontName=font_regular,
        fontSize=9.2,
        leading=13,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=3,
    )

    story = []

    # Contact & Link fragments
    contact_parts = []
    if portfolio.email:
        contact_parts.append(
            f'<a href="mailto:{escape(portfolio.email, quote=True)}" color="{"#FFFFFF" if template_id == "creative-resume" else link_hex}">'
            f'{escape(portfolio.email)}</a>'
        )
    if portfolio.phone_number:
        contact_parts.append(escape(portfolio.phone_number))
    if portfolio.location:
        contact_parts.append(escape(portfolio.location))

    link_parts = []
    link_color_hdr = '#E0F2FE' if template_id == 'creative-resume' else link_hex
    if portfolio.github_url:
        link_parts.append(_format_link(portfolio.github_url, 'GitHub', link_color_hdr))
    if portfolio.linkedin_url:
        link_parts.append(_format_link(portfolio.linkedin_url, 'LinkedIn', link_color_hdr))
    if portfolio.personal_website:
        link_parts.append(_format_link(portfolio.personal_website, 'Portfolio', link_color_hdr))

    contact_line = '  |  '.join(contact_parts + link_parts)

    # Header block by template
    if template_id == 'creative-resume':
        banner_cells = [[
            [
                Paragraph(escape(portfolio.full_name), name_style),
                Paragraph(escape(portfolio.professional_title or ''), role_style) if portfolio.professional_title else Spacer(1, 0),
                Paragraph(contact_line, contact_style) if contact_line else Spacer(1, 0),
            ]
        ]]
        banner = Table(banner_cells, colWidths=[doc.width])
        banner.setStyle(
            TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), accent),
                ('LEFTPADDING', (0, 0), (-1, -1), 12),
                ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ])
        )
        story.append(banner)
        story.append(Spacer(1, 6))
    else:
        story.append(Paragraph(escape(portfolio.full_name), name_style))
        if portfolio.professional_title:
            story.append(Paragraph(escape(portfolio.professional_title), role_style))
        if contact_line:
            story.append(Paragraph(contact_line, contact_style))
        story.append(Spacer(1, 4))
        line_thickness = 1.4 if template_id in ('modern-professional', 'executive-resume') else 0.8
        story.append(HRFlowable(width='100%', thickness=line_thickness, color=accent, spaceAfter=4))

    def add_section_header(title: str):
        label = title.upper() if template_id in ('ats-friendly', 'executive-resume') else title
        story.append(Paragraph(escape(label), section_heading_style))
        rule_color = colors.HexColor('#CBD5E1') if template_id == 'ats-friendly' else accent
        story.append(HRFlowable(width='100%', thickness=0.6, color=rule_color, spaceAfter=4))

    # 1. Summary
    summary_text = (resume.custom_summary or '').strip() or (portfolio.biography or '').strip()
    if included.get('summary', True) and summary_text:
        add_section_header('Professional Summary')
        story.append(Paragraph(escape(summary_text).replace('\n', '<br/>'), body_style))

    # 2. Skills
    skills = list(portfolio.skills.all())
    if included.get('skills', True) and skills:
        add_section_header('Skills')
        grouped = {}
        for sk in skills:
            grouped.setdefault(sk.category, []).append(sk)
        if template_id == 'ats-friendly':
            for category, items in grouped.items():
                names = ', '.join(escape(i.name) for i in items)
                story.append(Paragraph(f'<b>{escape(category)}:</b> {names}', body_style))
        else:
            rows = []
            for category, items in grouped.items():
                names = ', '.join(f'{escape(i.name)} ({i.proficiency}%)' for i in items)
                rows.append([
                    Paragraph(f'<b>{escape(category)}</b>', body_style),
                    Paragraph(names, body_style),
                ])
            tbl = Table(rows, colWidths=[doc.width * 0.30, doc.width * 0.70])
            tbl.setStyle(
                TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 0),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                    ('TOPPADDING', (0, 0), (-1, -1), 1),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ])
            )
            story.append(tbl)

    # 3. Experience
    experiences = list(portfolio.experiences.all())
    if included.get('experience', True) and experiences:
        add_section_header('Experience')
        for exp in experiences:
            start_str = exp.start_date.strftime('%b %Y') if exp.start_date else ''
            end_str = 'Present' if exp.currently_working else (exp.end_date.strftime('%b %Y') if exp.end_date else '')
            date_range = f'{start_str} - {end_str}'.strip(' -')
            story.append(Paragraph(f'{escape(exp.job_title)} - {escape(exp.company_name)}', item_title_style))
            meta_line = f'{escape(exp.employment_type)}' + (f'  |  {escape(date_range)}' if date_range else '')
            story.append(Paragraph(meta_line, item_meta_style))
            if exp.description:
                story.append(Paragraph(escape(exp.description).replace('\n', '<br/>'), body_style))

    # 4. Projects
    projects = list(portfolio.projects.all())
    if included.get('projects', True) and projects:
        add_section_header('Projects')
        for proj in projects:
            title_links = [escape(proj.title)]
            if proj.github_url:
                title_links.append(_format_link(proj.github_url, 'GitHub', link_hex))
            if proj.live_demo_url:
                title_links.append(_format_link(proj.live_demo_url, 'Live Demo', link_hex))
            story.append(Paragraph('  |  '.join(title_links), item_title_style))
            if proj.technologies_used:
                story.append(Paragraph(f'Technologies: {escape(proj.technologies_used)}', item_meta_style))
            if proj.description:
                story.append(Paragraph(escape(proj.description).replace('\n', '<br/>'), body_style))

    # 5. Education
    educations = list(portfolio.educations.all())
    if included.get('education', True) and educations:
        add_section_header('Education')
        for edu in educations:
            years = f'{edu.start_year} - {edu.end_year or "Present"}'
            title_text = escape(edu.degree)
            if edu.department:
                title_text += f' ({escape(edu.department)})'
            story.append(Paragraph(title_text, item_title_style))
            meta_bits = [escape(edu.institution_name), escape(years)]
            if edu.grade_or_cgpa:
                meta_bits.append(f'Grade: {escape(edu.grade_or_cgpa)}')
            story.append(Paragraph('  |  '.join(meta_bits), item_meta_style))
            if edu.description:
                story.append(Paragraph(escape(edu.description).replace('\n', '<br/>'), body_style))

    # 6. Certifications
    certifications = list(portfolio.certifications.all())
    if included.get('certifications', True) and certifications:
        add_section_header('Certifications')
        for cert in certifications:
            bits = [f'<b>{escape(cert.certificate_name)}</b> - {escape(cert.issuing_organization)}']
            if cert.issue_date:
                bits.append(cert.issue_date.strftime('%b %Y'))
            if cert.credential_url:
                bits.append(_format_link(cert.credential_url, 'Verify', link_hex))
            story.append(Paragraph('  |  '.join(bits), body_style))

    # 7. Achievements
    achievements = list(portfolio.achievements.all())
    if included.get('achievements', True) and achievements:
        add_section_header('Achievements')
        for ach in achievements:
            date_suffix = f' ({ach.achievement_date.strftime("%b %Y")})' if ach.achievement_date else ''
            story.append(Paragraph(f'<b>{escape(ach.title)}</b>{escape(date_suffix)}', item_title_style))
            if ach.description:
                story.append(Paragraph(escape(ach.description).replace('\n', '<br/>'), body_style))

    # Ensure doc builds cleanly even for an empty portfolio
    if len(story) <= 4:
        story.append(Paragraph('Add skills, education, experience, or projects to populate this resume.', body_style))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
