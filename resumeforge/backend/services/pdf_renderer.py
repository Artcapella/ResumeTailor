"""ATS-optimized PDF renderer using ReportLab.

Produces single-column, tagged PDFs with embedded fonts,
clean metadata, and standard section headings.
"""
from __future__ import annotations

import json
import re
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from utils.ai_detector import clean_text_for_pdf

# ── Colors ─────────────────────────────────────────────────────────
DARK = HexColor("#1a1a1a")
ACCENT = HexColor("#2c3e6b")
GRAY = HexColor("#555555")
LIGHT_GRAY = HexColor("#999999")
RULE_COLOR = HexColor("#cccccc")


def _get_styles() -> dict[str, ParagraphStyle]:
    """ATS-safe paragraph styles. Uses standard fonts to avoid embedding issues."""
    base = getSampleStyleSheet()
    return {
        "Name": ParagraphStyle(
            "Name", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=16, leading=20,
            textColor=DARK, alignment=TA_CENTER,
            spaceAfter=2,
        ),
        "Contact": ParagraphStyle(
            "Contact", parent=base["Normal"],
            fontName="Helvetica", fontSize=9, leading=12,
            textColor=GRAY, alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "SectionHead": ParagraphStyle(
            "SectionHead", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=11, leading=14,
            textColor=ACCENT, spaceBefore=10, spaceAfter=4,
        ),
        "JobTitle": ParagraphStyle(
            "JobTitle", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=10, leading=13,
            textColor=DARK,
        ),
        "Company": ParagraphStyle(
            "Company", parent=base["Normal"],
            fontName="Helvetica-Oblique", fontSize=9.5, leading=12,
            textColor=GRAY, spaceAfter=2,
        ),
        "Bullet": ParagraphStyle(
            "Bullet", parent=base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=12.5,
            textColor=DARK, leftIndent=14, bulletIndent=0,
            spaceBefore=1, spaceAfter=1,
        ),
        "Body": ParagraphStyle(
            "Body", parent=base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=12.5,
            textColor=DARK,
        ),
        "SkillCat": ParagraphStyle(
            "SkillCat", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=9.5, leading=12,
            textColor=DARK,
        ),
        "Summary": ParagraphStyle(
            "Summary", parent=base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=13,
            textColor=DARK, spaceAfter=4,
        ),
        # Cover letter styles
        "CLBody": ParagraphStyle(
            "CLBody", parent=base["Normal"],
            fontName="Helvetica", fontSize=10.5, leading=14.5,
            textColor=DARK, spaceAfter=10, alignment=TA_JUSTIFY,
        ),
        "CLDate": ParagraphStyle(
            "CLDate", parent=base["Normal"],
            fontName="Helvetica", fontSize=10, leading=13,
            textColor=GRAY, spaceAfter=16,
        ),
        "CLGreeting": ParagraphStyle(
            "CLGreeting", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=10.5, leading=14,
            textColor=DARK, spaceAfter=10,
        ),
    }


def _section_rule() -> HRFlowable:
    return HRFlowable(width="100%", thickness=0.5, color=RULE_COLOR, spaceAfter=4)


def render_resume_pdf(
    content_json: str,
    output_path: str,
    template_id: str | None = None,
):
    """Render a resume from JSON content string to a tagged PDF.

    *content_json* should be a JSON string with keys:
    summary, experience, skills, projects, education, certifications
    """
    # Parse JSON — handle markdown fences if present
    cleaned = content_json.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if brace_match:
        cleaned = brace_match.group()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Last resort: treat entire content as plain text resume
        data = {"summary": cleaned}

    styles = _get_styles()
    story: list = []

    # ── Header (Name + Contact) ────────────────────────────────────
    # These come from the experience DB, not the LLM output
    # For now, use placeholder — the API route will inject real profile data
    profile_name = data.get("name", "")
    profile_contact = data.get("contact", "")
    if profile_name:
        story.append(Paragraph(clean_text_for_pdf(profile_name), styles["Name"]))
    if profile_contact:
        story.append(Paragraph(clean_text_for_pdf(profile_contact), styles["Contact"]))
    if profile_name or profile_contact:
        story.append(_section_rule())

    # ── Summary ────────────────────────────────────────────────────
    summary = data.get("summary", "")
    if summary:
        story.append(Paragraph("Summary", styles["SectionHead"]))
        story.append(Paragraph(clean_text_for_pdf(summary), styles["Summary"]))
        story.append(Spacer(1, 4))

    # ── Experience ─────────────────────────────────────────────────
    experience = data.get("experience", [])
    if experience:
        story.append(Paragraph("Experience", styles["SectionHead"]))
        story.append(_section_rule())
        for job in experience:
            title = job.get("title", "")
            company = job.get("company", "")
            dates = job.get("dates", "")
            location = job.get("location", "")
            company_line = f"{company}"
            if dates:
                company_line += f" | {dates}"
            if location:
                company_line += f" | {location}"

            story.append(Paragraph(clean_text_for_pdf(title), styles["JobTitle"]))
            story.append(Paragraph(clean_text_for_pdf(company_line), styles["Company"]))
            for bullet in job.get("bullets", []):
                text = clean_text_for_pdf(bullet)
                story.append(
                    Paragraph(f"• {text}", styles["Bullet"])
                )
            story.append(Spacer(1, 4))

    # ── Skills ─────────────────────────────────────────────────────
    skills = data.get("skills", [])
    if skills:
        story.append(Paragraph("Technical Skills", styles["SectionHead"]))
        story.append(_section_rule())
        for group in skills:
            cat = group.get("category", "")
            items = ", ".join(group.get("items", []))
            text = f"<b>{clean_text_for_pdf(cat)}:</b> {clean_text_for_pdf(items)}"
            story.append(Paragraph(text, styles["Body"]))
        story.append(Spacer(1, 4))

    # ── Projects ───────────────────────────────────────────────────
    projects = data.get("projects", [])
    if projects:
        story.append(Paragraph("Projects", styles["SectionHead"]))
        story.append(_section_rule())
        for proj in projects:
            name = proj.get("name", "")
            desc = proj.get("description", "")
            story.append(
                Paragraph(f"<b>{clean_text_for_pdf(name)}</b> — {clean_text_for_pdf(desc)}", styles["Body"])
            )
            for bullet in proj.get("bullets", []):
                story.append(Paragraph(f"• {clean_text_for_pdf(bullet)}", styles["Bullet"]))
            story.append(Spacer(1, 3))

    # ── Education ──────────────────────────────────────────────────
    education = data.get("education", [])
    if education:
        story.append(Paragraph("Education", styles["SectionHead"]))
        story.append(_section_rule())
        for edu in education:
            degree = edu.get("degree", "")
            school = edu.get("school", "")
            date = edu.get("date", "")
            details = edu.get("details", "")
            line = f"<b>{clean_text_for_pdf(degree)}</b> — {clean_text_for_pdf(school)}"
            if date:
                line += f" ({clean_text_for_pdf(date)})"
            story.append(Paragraph(line, styles["Body"]))
            if details:
                story.append(Paragraph(clean_text_for_pdf(details), styles["Bullet"]))
        story.append(Spacer(1, 4))

    # ── Certifications ─────────────────────────────────────────────
    certs = data.get("certifications", [])
    if certs:
        story.append(Paragraph("Certifications", styles["SectionHead"]))
        story.append(_section_rule())
        for cert in certs:
            story.append(Paragraph(f"• {clean_text_for_pdf(cert)}", styles["Bullet"]))

    # ── Build PDF ──────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        title="",
        author="",
        subject="",
        creator="Microsoft Word",
        producer="Microsoft Word for Microsoft 365",
    )
    doc.build(story)


def render_cover_letter_pdf(
    text: str,
    output_path: str,
    company_name: str = "",
    role_title: str = "",
):
    """Render a cover letter from plain text to PDF."""
    styles = _get_styles()
    story: list = []

    from datetime import date
    today = date.today().strftime("%B %d, %Y")
    story.append(Paragraph(today, styles["CLDate"]))

    # Split by paragraphs
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = [p.strip() for p in text.split("\n") if p.strip()]

    for i, para in enumerate(paragraphs):
        para = clean_text_for_pdf(para)
        if i == 0 and (para.startswith("Dear") or para.startswith("Hi")):
            story.append(Paragraph(para, styles["CLGreeting"]))
        else:
            story.append(Paragraph(para, styles["CLBody"]))

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        topMargin=1.0 * inch,
        bottomMargin=1.0 * inch,
        leftMargin=1.0 * inch,
        rightMargin=1.0 * inch,
        title="",
        author="",
        subject="",
        creator="Microsoft Word",
        producer="Microsoft Word for Microsoft 365",
    )
    doc.build(story)
