"""LinkedIn data import — from manual export ZIP or public profile scraping."""
from __future__ import annotations

import csv
import io
import json
import os
import zipfile
from pathlib import Path

from tinydb import TinyDB

DB_PATH = os.getenv("DB_PATH", "./data/db.json")


def import_linkedin_export(zip_path: str) -> dict[str, int]:
    """Import data from a LinkedIn data export ZIP file.

    LinkedIn exports contain CSV files:
    - Positions.csv (work experience)
    - Education.csv
    - Skills.csv
    - Profile.csv (summary, headline)
    - Certifications.csv

    Returns counts of imported records per category.
    """
    counts: dict[str, int] = {}
    db = TinyDB(DB_PATH)

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

        # ── Positions ──────────────────────────────────────────────
        pos_file = _find_csv(names, "Positions", "Position")
        if pos_file:
            table = db.table("work")
            reader = _read_csv(zf, pos_file)
            count = 0
            for row in reader:
                entry = {
                    "job_title": row.get("Title", ""),
                    "company": row.get("Company Name", ""),
                    "start_date": _format_date(
                        row.get("Started On", "")
                    ),
                    "end_date": _format_date(
                        row.get("Finished On", "")
                    ) or None,
                    "location": row.get("Location", ""),
                    "bullets": [row.get("Description", "")]
                    if row.get("Description")
                    else [],
                    "technologies": [],
                }
                if entry["job_title"]:
                    table.insert(entry)
                    count += 1
            counts["work"] = count

        # ── Education ──────────────────────────────────────────────
        edu_file = _find_csv(names, "Education")
        if edu_file:
            table = db.table("education")
            reader = _read_csv(zf, edu_file)
            count = 0
            for row in reader:
                entry = {
                    "degree": f"{row.get('Degree Name', '')}",
                    "institution": row.get("School Name", ""),
                    "graduation_date": _format_date(row.get("End Date", "")),
                    "relevant_coursework": [],
                    "honors": [row.get("Activities and Societies", "")]
                    if row.get("Activities and Societies")
                    else [],
                }
                if entry["institution"]:
                    table.insert(entry)
                    count += 1
            counts["education"] = count

        # ── Skills ─────────────────────────────────────────────────
        skills_file = _find_csv(names, "Skills")
        if skills_file:
            table = db.table("skills")
            reader = _read_csv(zf, skills_file)
            skill_names = [
                row.get("Name", "") for row in reader if row.get("Name")
            ]
            if skill_names:
                table.insert(
                    {"category": "LinkedIn Skills", "items": skill_names}
                )
                counts["skills"] = len(skill_names)

        # ── Certifications ─────────────────────────────────────────
        cert_file = _find_csv(names, "Certifications", "Certification")
        if cert_file:
            table = db.table("certs")
            reader = _read_csv(zf, cert_file)
            count = 0
            for row in reader:
                entry = {
                    "name": row.get("Name", ""),
                    "issuer": row.get("Authority", ""),
                    "date": _format_date(row.get("Started On", "")),
                    "credential_id": row.get("License Number", ""),
                }
                if entry["name"]:
                    table.insert(entry)
                    count += 1
            counts["certs"] = count

        # ── Profile summary ────────────────────────────────────────
        profile_file = _find_csv(names, "Profile")
        if profile_file:
            reader = _read_csv(zf, profile_file)
            for row in reader:
                summary = row.get("Summary", "")
                if summary:
                    # Store as a setting rather than experience entry
                    settings_table = db.table("settings")
                    settings_table.upsert(
                        {"key": "linkedin_summary", "value": summary},
                        lambda r: r.get("key") == "linkedin_summary",
                    )
                    counts["profile"] = 1

    db.close()
    return counts


def _find_csv(names: list[str], *keywords: str) -> str | None:
    """Find a CSV file in the ZIP whose name contains any of the keywords."""
    for name in names:
        name_lower = name.lower()
        if name_lower.endswith(".csv"):
            for kw in keywords:
                if kw.lower() in name_lower:
                    return name
    return None


def _read_csv(zf: zipfile.ZipFile, name: str) -> list[dict]:
    """Read a CSV from inside a ZIP, returning list of row dicts."""
    with zf.open(name) as f:
        text = f.read().decode("utf-8-sig")  # Handle BOM
        reader = csv.DictReader(io.StringIO(text))
        return list(reader)


def _format_date(raw: str) -> str:
    """Normalize LinkedIn date strings to YYYY-MM format."""
    if not raw:
        return ""
    raw = raw.strip()
    # LinkedIn uses "Jan 2020" or "2020" formats
    import re

    match = re.match(r"(\w{3})\s+(\d{4})", raw)
    if match:
        months = {
            "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
            "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
            "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12",
        }
        mon = months.get(match.group(1), "01")
        return f"{match.group(2)}-{mon}"

    match = re.match(r"(\d{4})", raw)
    if match:
        return match.group(1)

    return raw
