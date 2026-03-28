"""CRUD routes for the experience database (TinyDB)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from tinydb import TinyDB, where

from models.experience import (
    Accomplishment,
    Certification,
    Education,
    Project,
    SkillGroup,
    UserProfile,
    WorkExperience,
)

DB_PATH = os.getenv("DB_PATH", "./data/db.json")
router = APIRouter()

# Valid table names and their Pydantic models
TABLE_MODELS: dict[str, type[BaseModel]] = {
    "work": WorkExperience,
    "projects": Project,
    "education": Education,
    "skills": SkillGroup,
    "certs": Certification,
    "accomplishments": Accomplishment,
}


def _db() -> TinyDB:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    return TinyDB(DB_PATH)


# ── List all entries ───────────────────────────────────────────────
@router.get("/")
async def list_all():
    """Return all experience entries grouped by category."""
    db = _db()
    result = {}
    for table_name in TABLE_MODELS:
        table = db.table(table_name)
        entries = table.all()
        # Inject TinyDB doc_id as "id"
        for entry in entries:
            entry["id"] = entry.doc_id
        result[table_name] = entries
    db.close()
    return result


@router.get("/{table_name}")
async def list_entries(table_name: str):
    """List entries in a specific table."""
    if table_name not in TABLE_MODELS:
        raise HTTPException(400, f"Invalid table: {table_name}. Use: {list(TABLE_MODELS.keys())}")
    db = _db()
    table = db.table(table_name)
    entries = table.all()
    for entry in entries:
        entry["id"] = entry.doc_id
    db.close()
    return entries


# ── Create entry ───────────────────────────────────────────────────
@router.post("/{table_name}")
async def create_entry(table_name: str, data: dict[str, Any]):
    """Add a new entry to the specified table."""
    if table_name not in TABLE_MODELS:
        raise HTTPException(400, f"Invalid table: {table_name}")

    model_cls = TABLE_MODELS[table_name]
    try:
        validated = model_cls(**data)
    except Exception as e:
        raise HTTPException(422, f"Validation error: {e}")

    db = _db()
    table = db.table(table_name)
    doc_id = table.insert(validated.model_dump(exclude={"id"}))
    db.close()
    return {"id": doc_id, "status": "created"}


# ── Update entry ───────────────────────────────────────────────────
@router.put("/{table_name}/{entry_id}")
async def update_entry(table_name: str, entry_id: int, data: dict[str, Any]):
    """Update an existing entry."""
    if table_name not in TABLE_MODELS:
        raise HTTPException(400, f"Invalid table: {table_name}")

    db = _db()
    table = db.table(table_name)
    existing = table.get(doc_id=entry_id)
    if not existing:
        db.close()
        raise HTTPException(404, f"Entry {entry_id} not found in {table_name}")

    # Merge: update only provided fields
    updated = {**existing, **data}
    updated.pop("id", None)  # Don't store 'id' as a field — it's the doc_id

    model_cls = TABLE_MODELS[table_name]
    try:
        validated = model_cls(**updated)
    except Exception as e:
        db.close()
        raise HTTPException(422, f"Validation error: {e}")

    table.update(validated.model_dump(exclude={"id"}), doc_ids=[entry_id])
    db.close()
    return {"id": entry_id, "status": "updated"}


# ── Delete entry ───────────────────────────────────────────────────
@router.delete("/{table_name}/{entry_id}")
async def delete_entry(table_name: str, entry_id: int):
    """Delete an entry."""
    if table_name not in TABLE_MODELS:
        raise HTTPException(400, f"Invalid table: {table_name}")

    db = _db()
    table = db.table(table_name)
    existing = table.get(doc_id=entry_id)
    if not existing:
        db.close()
        raise HTTPException(404, f"Entry {entry_id} not found in {table_name}")

    table.remove(doc_ids=[entry_id])
    db.close()
    return {"id": entry_id, "status": "deleted"}


# ── Profile (contact info) ────────────────────────────────────────
@router.get("/profile/info")
async def get_profile():
    """Get the user's profile / contact info."""
    db = _db()
    table = db.table("profile")
    entries = table.all()
    db.close()
    if entries:
        return entries[0]
    return UserProfile().model_dump()


@router.put("/profile/info")
async def update_profile(data: dict[str, Any]):
    """Update the user's profile / contact info."""
    try:
        validated = UserProfile(**data)
    except Exception as e:
        raise HTTPException(422, f"Validation error: {e}")

    db = _db()
    table = db.table("profile")
    table.truncate()  # Only one profile
    table.insert(validated.model_dump())
    db.close()
    return {"status": "updated"}


# ── LinkedIn import ────────────────────────────────────────────────
@router.post("/import/linkedin")
async def import_linkedin(file: UploadFile = File(...)):
    """Import experience data from a LinkedIn data export ZIP."""
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(400, "Please upload a LinkedIn data export .zip file")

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

    return {"status": "imported", "counts": counts}
