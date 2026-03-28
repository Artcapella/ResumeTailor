"""Pydantic models for generation requests and results."""
from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel


class GenerateRequest(BaseModel):
    job_text: str
    user_notes: str = ""
    generate_resume: bool = True
    generate_cover_letter: bool = True
    template_id: Optional[str] = None
    opt_out_ai_screening: bool = False  # Adds polite human-review note


class PersonaType(str, Enum):
    TECHNICAL_AUDITOR = "technical_auditor"
    STARTUP_FOUNDER = "startup_founder"
    CORPORATE_VP = "corporate_vp"
    HIRING_MANAGER = "hiring_manager"
    RECRUITER = "recruiter"


class JDAnalysis(BaseModel):
    company_name: str = ""
    role_title: str = ""
    seniority_level: str = ""  # "entry", "mid", "senior", "lead", "principal"
    required_skills: list[str] = []
    preferred_skills: list[str] = []
    required_keywords: list[str] = []  # Exact terms to mirror
    responsibilities: list[str] = []
    team_context: str = ""
    remote_policy: str = ""
    salary_range: str = ""
    persona: PersonaType = PersonaType.HIRING_MANAGER
    raw_thinking: str = ""


class GapItem(BaseModel):
    skill: str
    status: str  # "matched", "partial", "missing"
    suggestion: str = ""  # How to bridge the gap


class GapAnalysis(BaseModel):
    matched: list[GapItem] = []
    partial: list[GapItem] = []
    missing: list[GapItem] = []
    coverage_score: float = 0.0  # 0-100


class ATSScanResult(BaseModel):
    score: int = 0
    issues: list[str] = []
    warnings: list[str] = []
    passed: list[str] = []
    plain_text: str = ""


class GenerationResult(BaseModel):
    resume_pdf_path: Optional[str] = None
    cover_letter_pdf_path: Optional[str] = None
    jd_analysis: Optional[JDAnalysis] = None
    gap_analysis: Optional[GapAnalysis] = None
    ats_scan: Optional[ATSScanResult] = None
    thinking_log: str = ""
    ai_flags: list[dict] = []
    outreach_suggestion: str = ""
