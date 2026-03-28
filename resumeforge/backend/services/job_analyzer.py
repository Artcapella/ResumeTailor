"""Analyze a job description — extract requirements, keywords, persona."""
from __future__ import annotations

import json
import re

from models.generation import JDAnalysis, PersonaType
from services.llm_client import llm

JD_ANALYSIS_PROMPT = """You are an expert technical recruiter and ATS specialist.
Analyze the following job description and return a JSON object with these fields:

{
  "company_name": "...",
  "role_title": "exact title from posting",
  "seniority_level": "entry|mid|senior|lead|principal",
  "required_skills": ["skill1", "skill2"],
  "preferred_skills": ["skill1", "skill2"],
  "required_keywords": ["exact phrases to mirror in resume"],
  "responsibilities": ["key responsibility 1", ...],
  "team_context": "description of team/org if mentioned",
  "remote_policy": "remote|hybrid|onsite|unspecified",
  "salary_range": "if mentioned, otherwise empty string"
}

IMPORTANT:
- required_keywords should be EXACT phrases from the JD that an ATS would match on
- Include both acronyms and full forms: "NLP" AND "Natural Language Processing"
- required_skills = explicitly stated as required
- preferred_skills = "nice to have" or "preferred" or "bonus"
- Be thorough — miss nothing

Think step by step about what this role actually needs before producing JSON.
Return ONLY valid JSON after your reasoning."""

PERSONA_PROMPT = """Based on the job description analysis and company context below,
classify the most likely hiring decision-maker persona as ONE of:
- technical_auditor: Values process, security, compliance, precision. Academic tone.
- startup_founder: Values speed, growth, versatility. Energetic, outcome-driven.
- corporate_vp: Values revenue, scale, strategy. Formal, metric-heavy.
- hiring_manager: Values team fit, technical depth, collaboration. Balanced tone.
- recruiter: Values keywords, formatting, clear progression. Surface-level scan.

Return ONLY the persona name (e.g. "technical_auditor"), nothing else.

JD Analysis: {jd_analysis}
Company Context: {company_context}"""


async def analyze_job_description(job_text: str) -> JDAnalysis:
    """Parse a job listing into structured requirements."""
    result = await llm.generate(
        system_prompt=JD_ANALYSIS_PROMPT,
        user_prompt=job_text,
        temperature=0.3,  # Low temp for factual extraction
    )

    thinking = result["thinking"]
    response = result["response"]

    # Extract JSON from response (handle markdown fences)
    json_str = response
    json_match = re.search(r"```(?:json)?\s*(.*?)```", response, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        # Fallback: try to find any JSON object in the text
        brace_match = re.search(r"\{.*\}", response, re.DOTALL)
        if brace_match:
            data = json.loads(brace_match.group())
        else:
            data = {}

    analysis = JDAnalysis(
        company_name=data.get("company_name", ""),
        role_title=data.get("role_title", ""),
        seniority_level=data.get("seniority_level", "mid"),
        required_skills=data.get("required_skills", []),
        preferred_skills=data.get("preferred_skills", []),
        required_keywords=data.get("required_keywords", []),
        responsibilities=data.get("responsibilities", []),
        team_context=data.get("team_context", ""),
        remote_policy=data.get("remote_policy", "unspecified"),
        salary_range=data.get("salary_range", ""),
        raw_thinking=thinking,
    )
    return analysis


async def detect_persona(
    jd_analysis: JDAnalysis, company_context: str
) -> PersonaType:
    """Classify the likely hiring persona for tone adjustment."""
    prompt = PERSONA_PROMPT.format(
        jd_analysis=jd_analysis.model_dump_json(),
        company_context=company_context[:2000],
    )
    result = await llm.generate(
        system_prompt="You are a hiring process analyst.",
        user_prompt=prompt,
        temperature=0.2,
    )
    persona_str = result["response"].strip().lower().replace('"', "").replace("'", "")
    try:
        return PersonaType(persona_str)
    except ValueError:
        return PersonaType.HIRING_MANAGER
