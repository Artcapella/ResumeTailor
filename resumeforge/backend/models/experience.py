"""Pydantic models for the experience database."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class WorkExperience(BaseModel):
    id: Optional[int] = None
    job_title: str
    company: str
    start_date: str  # "YYYY-MM"
    end_date: Optional[str] = None  # None → current role
    location: Optional[str] = None
    bullets: list[str]  # User's own phrasing — AI will refine, not replace
    technologies: list[str] = []


class Project(BaseModel):
    id: Optional[int] = None
    name: str
    description: str
    technologies: list[str]
    outcomes: list[str]  # Quantified results
    github_url: Optional[str] = None
    date: Optional[str] = None


class Education(BaseModel):
    id: Optional[int] = None
    degree: str
    institution: str
    graduation_date: str
    gpa: Optional[float] = None
    relevant_coursework: list[str] = []
    honors: list[str] = []


class SkillGroup(BaseModel):
    id: Optional[int] = None
    category: str  # "Languages", "Frameworks", "Cloud", "Tools", …
    items: list[str]


class Certification(BaseModel):
    id: Optional[int] = None
    name: str
    issuer: str
    date: Optional[str] = None
    credential_id: Optional[str] = None


class Accomplishment(BaseModel):
    id: Optional[int] = None
    title: str
    description: str
    date: Optional[str] = None
    category: str  # "Publication", "Award", "Talk", "Open Source", …


class UserProfile(BaseModel):
    """Top-level profile fields (name, contact, links)."""
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    website_url: str = ""
    summary: str = ""  # Brief professional summary in the user's own words
