"""Template listing routes."""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()

# Built-in templates — these map to rendering logic in pdf_renderer
BUILT_IN_TEMPLATES = [
    {
        "id": "standard",
        "name": "Standard ATS",
        "description": "Clean single-column layout. Works with all ATS systems.",
        "best_for": ["general", "corporate", "enterprise"],
    },
    {
        "id": "technical",
        "name": "Technical / DS-ML",
        "description": "Emphasizes skills and projects. Ideal for data science and ML roles.",
        "best_for": ["data_science", "machine_learning", "engineering"],
    },
    {
        "id": "academic",
        "name": "Academic CV",
        "description": "Includes publications, teaching, and research sections.",
        "best_for": ["research", "academic", "phd"],
    },
    {
        "id": "startup",
        "name": "Startup Focused",
        "description": "Compact, energetic format. Highlights impact and versatility.",
        "best_for": ["startup", "growth_stage"],
    },
]


@router.get("/")
async def list_templates():
    return BUILT_IN_TEMPLATES


@router.get("/{template_id}")
async def get_template(template_id: str):
    for t in BUILT_IN_TEMPLATES:
        if t["id"] == template_id:
            return t
    return {"error": "Template not found"}
