"""Resume & cover letter generation pipeline — orchestrates all services."""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any, Callable, Coroutine, Optional

from models.generation import (
    GenerationResult,
    JDAnalysis,
    JobStatus,
    PersonaType,
)
from services.ats_scanner import scan_pdf
from services.experience_matcher import format_matched_for_prompt, match_experience
from services.gap_analyzer import analyze_gaps
from services.job_analyzer import analyze_job_description, detect_persona
from services.llm_client import llm
from services.pdf_renderer import render_resume_pdf, render_cover_letter_pdf
from services.pdf_sanitizer import sanitize_pdf
from services.web_searcher import web_searcher
from utils.ai_detector import clean_text_for_pdf, scan_for_ai_phrases

EXPORTS_DIR = Path(os.getenv("EXPORTS_DIR", "./data/exports"))
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Lazily import JobStatus from queue_manager to avoid circular imports
from services.queue_manager import JobStatus

# ── Prompt templates ───────────────────────────────────────────────

RESUME_SYSTEM_PROMPT = """You are writing a resume for a real person applying to a specific job.
Your output will be submitted directly to an Applicant Tracking System and then read by a human.

ABSOLUTE RULES:
1. NEVER use these words: realm, intricate, showcasing, pivotal, delve, spearheaded,
   leveraged, orchestrated, synergized, cutting-edge, state-of-the-art, groundbreaking,
   passionate, thrilled, innovative, robust, utilize, facilitate, holistic, paradigm,
   best-in-class, thought leader, dynamic environment, furthermore, moreover
2. Start bullets with direct action verbs: built, created, designed, reduced, increased,
   analyzed, deployed, automated, migrated, trained, optimized, implemented
3. Every achievement bullet MUST have a specific number (%, $, time, users, team size).
   Use non-round numbers for authenticity: "47%" not "50%", "1,847 users" not "2,000 users"
4. Use EXACT keywords from the job description, embedded naturally in achievement context.
5. Write in a plain, direct style — imagine explaining your work to a smart colleague.
6. Include both acronym AND full form on first use: "Natural Language Processing (NLP)"
7. Do NOT invent experiences. Only rephrase and organize what the candidate has provided.
8. Match the exact job title format from the posting.

FORMAT — return a JSON object:
{
  "summary": "2-3 sentence professional summary (no buzzwords)",
  "experience": [
    {
      "title": "...", "company": "...", "dates": "...", "location": "...",
      "bullets": ["achievement 1", "achievement 2", ...]
    }
  ],
  "skills": [{"category": "...", "items": ["skill1", "skill2"]}],
  "projects": [{"name": "...", "description": "...", "bullets": ["..."]}],
  "education": [{"degree": "...", "school": "...", "date": "...", "details": "..."}],
  "certifications": ["cert1", "cert2"]
}

Return ONLY the JSON object after your thinking."""

COVER_LETTER_SYSTEM_PROMPT = """You are writing a cover letter for a real person.
It will be read by a hiring manager — possibly after passing through an ATS.

RULES:
1. Write in first person ("I"), conversational but professional tone.
2. NO: "Dear Hiring Manager" openers. Use the company name: "Dear [Company] Team,"
3. NO: "I am writing to express my interest" — start with something specific about
   the company or role that genuinely connects to the candidate's experience.
4. NO AI clichés: passionate, thrilled, leveraged, spearheaded, innovative, etc.
5. 3-4 short paragraphs: hook → relevant experience → why this company → close.
6. Include 2-3 specific keywords from the job description naturally.
7. Reference a real achievement from the candidate's experience with a number.
8. End with a direct, non-generic close. Not "I look forward to discussing" —
   instead reference something specific about the role or next steps.
9. Keep under 350 words total.

Return the cover letter text only — no JSON, no markdown, just the letter."""

HUMANIZER_PROMPT = """Review the following text that will be used in a job application.
Your ONLY job is to make it sound like a real human wrote it, NOT an AI.

Specifically:
1. Replace any remaining corporate jargon or AI-typical phrases with plain language
2. Vary sentence length — mix short punchy sentences with longer ones
3. If you see phrases like "proven track record", "results-driven", "passionate about",
   replace them with something specific and genuine
4. Keep all factual content, numbers, and keywords intact — only change phrasing
5. Add occasional casual connectors: "which meant", "so I", "turns out"
6. Do NOT add new content or embellish — only rephrase for natural voice

Return the improved text only."""

PERSONA_INSTRUCTIONS = {
    PersonaType.TECHNICAL_AUDITOR: (
        "The likely reviewer is a technical lead who values precision, process, and depth. "
        "Emphasize: specific tools and versions, methodology, testing practices, security awareness. "
        "Tone: precise, detailed, slightly academic. Use technical jargon accurately."
    ),
    PersonaType.STARTUP_FOUNDER: (
        "The likely reviewer is a startup founder/leader who values speed and versatility. "
        "Emphasize: shipping speed, wearing multiple hats, end-to-end ownership, growth metrics. "
        "Tone: energetic, outcome-driven, direct. Show breadth and initiative."
    ),
    PersonaType.CORPORATE_VP: (
        "The likely reviewer is a senior executive who values revenue impact and scale. "
        "Emphasize: business outcomes, cost savings, team leadership, cross-org collaboration. "
        "Tone: formal but not stiff, metric-heavy, strategic. Lead with dollar/percentage impact."
    ),
    PersonaType.HIRING_MANAGER: (
        "The likely reviewer is a direct hiring manager who values team fit and technical depth. "
        "Emphasize: collaboration, mentorship, specific technical contributions, project ownership. "
        "Tone: balanced, competent, collegial. Show you'd be a great teammate."
    ),
    PersonaType.RECRUITER: (
        "The initial screener is likely a recruiter scanning for keyword matches and clear formatting. "
        "Emphasize: exact keyword alignment, clear section headings, quantified results. "
        "Tone: clean, scannable, keyword-optimized. Make their job easy."
    ),
}

OUTREACH_PROMPT = """Based on the following job and company info, draft a brief LinkedIn message
to a potential connection at the company. It should be:
- 3-4 sentences maximum
- Genuine and non-salesy
- Reference something specific about the company or team
- NOT mention AI or automation
- Sound like a real person reaching out

Company: {company}
Role: {role}
Company context: {context}

Return only the message text."""


async def run_generation_pipeline(
    job_text: str,
    user_notes: str,
    generate_resume: bool = True,
    generate_cover_letter: bool = True,
    template_id: str | None = None,
    opt_out: bool = False,
    progress_callback: Callable | None = None,
) -> dict:
    """Full orchestration pipeline. Returns a result dict."""

    thinking_log_parts: list[str] = []

    async def progress(status: JobStatus, msg: str, pct: int = 0):
        if progress_callback:
            await progress_callback(status, msg, pct)

    # ── Step 1: Analyze JD ─────────────────────────────────────────
    await progress(JobStatus.ANALYZING, "Analyzing job description…", 5)
    jd = await analyze_job_description(job_text)
    thinking_log_parts.append(f"## JD Analysis Reasoning\n{jd.raw_thinking}")

    # ── Step 2: Web search ─────────────────────────────────────────
    await progress(JobStatus.RESEARCHING, f"Researching {jd.company_name}…", 15)
    company_results = await web_searcher.research_company(jd.company_name)
    company_context = web_searcher.summarize_results(company_results)

    # Summarize via LLM to reduce noise
    if company_context.strip():
        summary_result = await llm.generate(
            system_prompt="Summarize the following search results about a company in 3-4 sentences. Focus on: culture, tech stack, recent news, team structure.",
            user_prompt=company_context[:3000],
            temperature=0.3,
        )
        company_summary = summary_result["response"]
    else:
        company_summary = "No company information found via web search."
    thinking_log_parts.append(f"## Company Research\n{company_summary}")

    # ── Step 3: Detect persona ─────────────────────────────────────
    await progress(JobStatus.ANALYZING, "Identifying hiring persona…", 25)
    persona = await detect_persona(jd, company_summary)
    jd.persona = persona
    thinking_log_parts.append(f"## Detected Persona\n{persona.value}")

    # ── Step 4: Match experience ───────────────────────────────────
    await progress(JobStatus.MATCHING, "Matching your experience…", 35)
    matched = await match_experience(jd)
    matched_text = format_matched_for_prompt(matched)

    # ── Step 5: Gap analysis ───────────────────────────────────────
    await progress(JobStatus.MATCHING, "Analyzing skill gaps…", 45)
    gaps = await analyze_gaps(jd, matched_text)
    gap_text = _format_gaps(gaps)
    thinking_log_parts.append(f"## Gap Analysis\n{gap_text}")

    result: dict[str, Any] = {
        "jd_analysis": jd.model_dump(),
        "gap_analysis": gaps.model_dump(),
        "thinking_log": "",
        "ai_flags": [],
        "outreach_suggestion": "",
    }

    # ── Step 6: Generate resume ────────────────────────────────────
    resume_pdf_path = None
    if generate_resume:
        await progress(JobStatus.GENERATING, "Generating resume content…", 55)

        persona_instr = PERSONA_INSTRUCTIONS.get(persona, "")
        user_prompt = (
            f"JOB DESCRIPTION:\n{job_text}\n\n"
            f"JOB ANALYSIS:\n{jd.model_dump_json()}\n\n"
            f"COMPANY CONTEXT:\n{company_summary}\n\n"
            f"PERSONA INSTRUCTIONS:\n{persona_instr}\n\n"
            f"CANDIDATE EXPERIENCE:\n{matched_text}\n\n"
            f"SKILL GAPS (bridge these where possible):\n{gap_text}\n\n"
            f"USER NOTES:\n{user_notes}\n\n"
            f"Generate the resume JSON now. Think carefully first."
        )

        resume_result = await llm.generate(
            system_prompt=RESUME_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.6,
        )
        thinking_log_parts.append(f"## Resume Generation Reasoning\n{resume_result['thinking']}")

        # ── Step 7: Humanize ───────────────────────────────────────
        await progress(JobStatus.HUMANIZING, "Humanizing language…", 65)
        humanized = await llm.generate(
            system_prompt=HUMANIZER_PROMPT,
            user_prompt=resume_result["response"],
            temperature=0.5,
        )
        resume_json_str = humanized["response"]

        # Check for AI flags
        ai_flags = scan_for_ai_phrases(resume_json_str)
        result["ai_flags"] = ai_flags

        # ── Step 8: Render PDF ─────────────────────────────────────
        await progress(JobStatus.RENDERING, "Rendering PDF…", 75)
        filename = f"Resume_{uuid.uuid4().hex[:8]}.pdf"
        resume_pdf_path = str(EXPORTS_DIR / filename)
        render_resume_pdf(resume_json_str, resume_pdf_path, template_id)

        # ── Step 9: Sanitize ───────────────────────────────────────
        await progress(JobStatus.SANITIZING, "Cleaning PDF metadata…", 80)
        sanitize_pdf(resume_pdf_path)

        result["resume_pdf_path"] = resume_pdf_path
        result["resume_filename"] = filename

    # ── Step 10: Cover letter ──────────────────────────────────────
    cl_pdf_path = None
    if generate_cover_letter:
        await progress(JobStatus.GENERATING, "Writing cover letter…", 85)

        cl_user_prompt = (
            f"JOB: {jd.role_title} at {jd.company_name}\n"
            f"JD KEYWORDS: {', '.join(jd.required_keywords[:15])}\n"
            f"COMPANY CONTEXT: {company_summary}\n"
            f"PERSONA: {persona.value} — {PERSONA_INSTRUCTIONS.get(persona, '')}\n"
            f"CANDIDATE EXPERIENCE:\n{matched_text[:2000]}\n"
            f"USER NOTES: {user_notes}\n\n"
            f"Write the cover letter now."
        )

        cl_result = await llm.generate(
            system_prompt=COVER_LETTER_SYSTEM_PROMPT,
            user_prompt=cl_user_prompt,
            temperature=0.7,
        )
        thinking_log_parts.append(f"## Cover Letter Reasoning\n{cl_result['thinking']}")

        # Humanize
        cl_humanized = await llm.generate(
            system_prompt=HUMANIZER_PROMPT,
            user_prompt=cl_result["response"],
            temperature=0.5,
        )
        cl_text = clean_text_for_pdf(cl_humanized["response"])

        # Render
        await progress(JobStatus.RENDERING, "Rendering cover letter PDF…", 90)
        cl_filename = f"CoverLetter_{uuid.uuid4().hex[:8]}.pdf"
        cl_pdf_path = str(EXPORTS_DIR / cl_filename)
        render_cover_letter_pdf(cl_text, cl_pdf_path, jd.company_name, jd.role_title)

        sanitize_pdf(cl_pdf_path)
        result["cover_letter_pdf_path"] = cl_pdf_path
        result["cover_letter_filename"] = cl_filename

    # ── Step 11: ATS scan ──────────────────────────────────────────
    if resume_pdf_path:
        await progress(JobStatus.SCANNING, "Running ATS compatibility scan…", 95)
        ats = scan_pdf(resume_pdf_path)
        result["ats_scan"] = ats.__dict__

    # ── Step 12: Outreach suggestion ───────────────────────────────
    if jd.company_name:
        try:
            outreach_result = await llm.generate(
                system_prompt="You draft brief networking messages.",
                user_prompt=OUTREACH_PROMPT.format(
                    company=jd.company_name,
                    role=jd.role_title,
                    context=company_summary[:500],
                ),
                temperature=0.7,
            )
            result["outreach_suggestion"] = outreach_result["response"]
        except Exception:
            result["outreach_suggestion"] = ""

    result["thinking_log"] = "\n\n---\n\n".join(thinking_log_parts)
    return result


def _format_gaps(gaps) -> str:
    lines = []
    if gaps.matched:
        lines.append("MATCHED: " + ", ".join(g.skill for g in gaps.matched))
    if gaps.partial:
        for g in gaps.partial:
            lines.append(f"PARTIAL — {g.skill}: {g.suggestion}")
    if gaps.missing:
        for g in gaps.missing:
            lines.append(f"MISSING — {g.skill}: {g.suggestion}")
    lines.append(f"Coverage: {gaps.coverage_score}%")
    return "\n".join(lines)
