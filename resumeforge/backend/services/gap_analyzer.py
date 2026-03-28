"""Skill-gap analysis between JD requirements and user experience."""
from __future__ import annotations

from models.generation import GapAnalysis, GapItem, JDAnalysis
from services.llm_client import llm

GAP_PROMPT = """You are a career strategist. Given:
1. A list of required and preferred skills from a job description
2. A summary of the candidate's experience

For EACH required/preferred skill, classify it as:
- "matched" if the candidate clearly has it
- "partial" if the candidate has adjacent/transferable experience
- "missing" if there is no evidence of it

For "partial" and "missing" items, suggest how the candidate could frame their
existing experience to bridge the gap. For example, if the JD requires "AWS Lambda"
but the candidate has "Azure Functions", suggest emphasizing "serverless architecture".

Return a JSON array of objects:
[
  {"skill": "Python", "status": "matched", "suggestion": ""},
  {"skill": "AWS Lambda", "status": "partial", "suggestion": "Frame Azure Functions as serverless architecture experience"},
  {"skill": "Kubernetes", "status": "missing", "suggestion": "Mention Docker experience and willingness to learn container orchestration"}
]

Return ONLY the JSON array."""


async def analyze_gaps(jd: JDAnalysis, matched_text: str) -> GapAnalysis:
    """Compare JD requirements against matched experience."""
    all_skills = list(set(jd.required_skills + jd.preferred_skills))
    if not all_skills:
        return GapAnalysis(coverage_score=100.0)

    user_prompt = (
        f"Required skills: {jd.required_skills}\n"
        f"Preferred skills: {jd.preferred_skills}\n\n"
        f"Candidate experience:\n{matched_text[:4000]}"
    )

    result = await llm.generate(
        system_prompt=GAP_PROMPT,
        user_prompt=user_prompt,
        temperature=0.3,
    )

    import json, re

    response = result["response"]
    # Extract JSON array
    bracket_match = re.search(r"\[.*\]", response, re.DOTALL)
    items: list[dict] = []
    if bracket_match:
        try:
            items = json.loads(bracket_match.group())
        except json.JSONDecodeError:
            pass

    matched_items = [GapItem(**i) for i in items if i.get("status") == "matched"]
    partial_items = [GapItem(**i) for i in items if i.get("status") == "partial"]
    missing_items = [GapItem(**i) for i in items if i.get("status") == "missing"]

    total = len(items) or 1
    matched_count = len(matched_items) + 0.5 * len(partial_items)
    coverage = round((matched_count / total) * 100, 1)

    return GapAnalysis(
        matched=matched_items,
        partial=partial_items,
        missing=missing_items,
        coverage_score=coverage,
    )
