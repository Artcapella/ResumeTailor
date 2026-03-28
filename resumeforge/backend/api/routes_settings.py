"""Settings routes — default resume, LinkedIn, preferences."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File
from tinydb import TinyDB

DB_PATH = os.getenv("DB_PATH", "./data/db.json")
DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))

router = APIRouter()


def _db() -> TinyDB:
    return TinyDB(DB_PATH)


@router.get("/")
async def get_settings():
    """Return all app settings."""
    db = _db()
    table = db.table("settings")
    entries = table.all()
    db.close()
    settings = {e["key"]: e["value"] for e in entries if "key" in e}

    # Add file existence checks
    resume_path = DATA_DIR / "default_resume.pdf"
    settings["has_default_resume"] = resume_path.exists()
    settings["linkedin_export_imported"] = bool(settings.get("linkedin_imported"))

    return settings


@router.put("/")
async def update_settings(data: dict):
    """Update settings (key-value pairs)."""
    db = _db()
    table = db.table("settings")
    for key, value in data.items():
        table.upsert(
            {"key": key, "value": value},
            lambda r, k=key: r.get("key") == k,
        )
    db.close()
    return {"status": "updated"}


@router.post("/resume")
async def upload_default_resume(file: UploadFile = File(...)):
    """Upload the user's current resume as a reference."""
    if not file.filename:
        raise HTTPException(400, "No file provided")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".docx", ".doc"):
        raise HTTPException(400, "Please upload a PDF or Word document")

    dest = DATA_DIR / f"default_resume{suffix}"
    content = await file.read()
    dest.write_bytes(content)

    return {"status": "uploaded", "path": str(dest), "size_kb": round(len(content) / 1024, 1)}


@router.post("/linkedin")
async def upload_linkedin_export(file: UploadFile = File(...)):
    """Upload a LinkedIn data export ZIP for importing."""
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(400, "Please upload a .zip file from LinkedIn data export")

    import tempfile
    from services.linkedin_service import import_linkedin_export

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        counts = import_linkedin_export(tmp_path)
    finally:
        os.unlink(tmp_path)

    # Mark as imported
    db = _db()
    table = db.table("settings")
    table.upsert(
        {"key": "linkedin_imported", "value": True},
        lambda r: r.get("key") == "linkedin_imported",
    )
    db.close()

    return {"status": "imported", "counts": counts}


@router.put("/linkedin-url")
async def set_linkedin_url(data: dict):
    """Store the user's LinkedIn profile URL."""
    url = data.get("url", "")
    if url and "linkedin.com" not in url:
        raise HTTPException(400, "Please provide a valid LinkedIn URL")

    db = _db()
    table = db.table("settings")
    table.upsert(
        {"key": "linkedin_url", "value": url},
        lambda r: r.get("key") == "linkedin_url",
    )
    db.close()
    return {"status": "updated"}
