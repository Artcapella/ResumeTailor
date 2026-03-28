"""Match user experience entries to job description requirements."""
from __future__ import annotations

import os
from pathlib import Path

from tinydb import TinyDB

from models.generation import JDAnalysis


DB_PATH = os.getenv("DB_PATH", "./data/db.json")


def _get_db() -> TinyDB:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(DB_PATH)


def _keyword_overlap(text: str, keywords: list[str]) -> int:
    """Count how many keywords appear in *text* (case-insensitive)."""
    text_lower = text.lower()
    return sum(1 for kw in keywords if kw.lower() in text_lower)


async def match_experience(jd: JDAnalysis) -> dict:
    """Return ranked experience entries most relevant to *jd*.

    Returns a dict with keys: work, projects, education, skills, certs, accomplishments.
    Each value is a list sorted by relevance (best first).
    """
    db = _get_db()
    all_keywords = list(set(jd.required_skills + jd.preferred_skills + jd.required_keywords))

    matched: dict[str, list] = {}

    for table_name in ["work", "projects", "education", "skills", "certs", "accomplishments"]:
        table = db.table(table_name)
        entries = table.all()

        scored: list[tuple[int, dict]] = []
        for entry in entries:
            flat_text = " ".join(str(v) for v in entry.values() if isinstance(v, (str, list)))
            if isinstance(flat_text, list):
                flat_text = " ".join(flat_text)
            score = _keyword_overlap(flat_text, all_keywords)
            scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        matched[table_name] = [entry for _, entry in scored]

    db.close()
    return matched


def format_matched_for_prompt(matched: dict) -> str:
    """Turn matched experience into a readable text block for the LLM."""
    sections: list[str] = []

    if matched.get("work"):
        sections.append("### Work Experience")
        for w in matched["work"][:5]:  # Top 5 roles
            title = w.get("job_title", "")
            company = w.get("company", "")
            dates = f"{w.get('start_date', '')} – {w.get('end_date', 'Present')}"
            sections.append(f"**{title}** at {company} ({dates})")
            for b in w.get("bullets", []):
                sections.append(f"  - {b}")
            techs = w.get("technologies", [])
            if techs:
                sections.append(f"  Technologies: {', '.join(techs)}")
            sections.append("")

    if matched.get("projects"):
        sections.append("### Projects")
        for p in matched["projects"][:5]:
            sections.append(f"**{p.get('name', '')}**: {p.get('description', '')}")
            for o in p.get("outcomes", []):
                sections.append(f"  - {o}")
            techs = p.get("technologies", [])
            if techs:
                sections.append(f"  Technologies: {', '.join(techs)}")
            sections.append("")

    if matched.get("education"):
        sections.append("### Education")
        for e in matched["education"]:
            sections.append(
                f"**{e.get('degree', '')}** — {e.get('institution', '')} "
                f"({e.get('graduation_date', '')})"
            )
            gpa = e.get("gpa")
            if gpa:
                sections.append(f"  GPA: {gpa}")
            courses = e.get("relevant_coursework", [])
            if courses:
                sections.append(f"  Relevant coursework: {', '.join(courses)}")
            sections.append("")

    if matched.get("skills"):
        sections.append("### Skills")
        for s in matched["skills"]:
            sections.append(f"**{s.get('category', '')}**: {', '.join(s.get('items', []))}")
        sections.append("")

    if matched.get("certs"):
        sections.append("### Certifications")
        for c in matched["certs"]:
            sections.append(f"- {c.get('name', '')} ({c.get('issuer', '')})")
        sections.append("")

    if matched.get("accomplishments"):
        sections.append("### Accomplishments")
        for a in matched["accomplishments"][:3]:
            sections.append(f"- **{a.get('title', '')}**: {a.get('description', '')}")
        sections.append("")

    return "\n".join(sections)
