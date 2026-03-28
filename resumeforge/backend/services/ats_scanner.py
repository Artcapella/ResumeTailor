"""ATS compatibility scanner — validates resume PDFs before submission."""
from __future__ import annotations

import os
import re
from pathlib import Path

from pypdf import PdfReader

from models.generation import ATSScanResult
from utils.ai_detector import scan_for_ai_phrases


STANDARD_HEADINGS = {
    "summary", "professional summary", "objective", "profile",
    "experience", "work experience", "professional experience",
    "education", "skills", "technical skills", "core competencies",
    "projects", "certifications", "publications",
    "awards", "honors", "volunteer", "interests",
}

SUSPICIOUS_METADATA = [
    "chatgpt", "openai", "anthropic", "reportlab", "latex",
    "claude", "gemini", "copilot", "jasper", "writesonic",
    "quillbot", "grammarly", "pdflatex", "xelatex",
]


def scan_pdf(pdf_path: str) -> ATSScanResult:
    """Run a comprehensive ATS compatibility check on a PDF."""
    reader = PdfReader(pdf_path)
    result = ATSScanResult()

    # ── Extract text ───────────────────────────────────────────────
    full_text = ""
    for page in reader.pages:
        text = page.extract_text()
        if text:
            full_text += text + "\n"
    result.plain_text = full_text

    if not full_text.strip():
        result.issues.append(
            "CRITICAL: No text could be extracted. PDF may be image-based or corrupted."
        )
        result.score = 0
        return result
    result.passed.append("Text is extractable and selectable")

    text_lower = full_text.lower()

    # ── Standard headings ──────────────────────────────────────────
    found_headings = [h for h in STANDARD_HEADINGS if h in text_lower]
    if len(found_headings) < 3:
        result.issues.append(
            f"Only {len(found_headings)} standard headings found ({', '.join(found_headings)}). "
            "Use standard names: Experience, Education, Skills, Projects."
        )
    else:
        result.passed.append(f"{len(found_headings)} standard headings detected")

    # ── Contact info in body ───────────────────────────────────────
    first_page = reader.pages[0].extract_text() or ""
    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", first_page))
    has_phone = bool(re.search(r"[\(]?\d{3}[\)]?[-.\s]?\d{3}[-.\s]?\d{4}", first_page))
    if not has_email:
        result.warnings.append("No email address found in extractable text")
    else:
        result.passed.append("Email address found")
    if not has_phone:
        result.warnings.append("No phone number found in extractable text")
    else:
        result.passed.append("Phone number found")

    # ── File size ──────────────────────────────────────────────────
    file_size = os.path.getsize(pdf_path)
    size_mb = file_size / (1024 * 1024)
    if size_mb > 2.0:
        result.issues.append(f"File size ({size_mb:.1f} MB) exceeds 2 MB — some ATS reject large files")
    elif size_mb > 1.0:
        result.warnings.append(f"File size ({size_mb:.1f} MB) is large — aim for under 1 MB")
    else:
        result.passed.append(f"File size OK ({size_mb:.1f} MB)")

    # ── Metadata cleanliness ───────────────────────────────────────
    meta = reader.metadata
    if meta:
        creator = str(meta.get("/Creator", "")).lower()
        producer = str(meta.get("/Producer", "")).lower()
        for s in SUSPICIOUS_METADATA:
            if s in creator or s in producer:
                result.issues.append(
                    f"Metadata contains '{s}' in Creator/Producer — immediate AI flag. "
                    "Run through the sanitizer."
                )
                break
        else:
            result.passed.append("Metadata appears clean")

    # ── AI phrase detection ────────────────────────────────────────
    ai_flags = scan_for_ai_phrases(full_text)
    high_flags = [f for f in ai_flags if f["severity"] == "high"]
    med_flags = [f for f in ai_flags if f["severity"] == "medium"]

    if high_flags:
        for f in high_flags:
            result.issues.append(
                f"High-risk AI phrase: \"{f['phrase']}\" — replace with: {f['suggestion']}"
            )
    if med_flags:
        for f in med_flags[:5]:  # Cap at 5 to avoid noise
            result.warnings.append(
                f"Potential AI phrase: \"{f['phrase']}\" — consider: {f['suggestion']}"
            )
    if not ai_flags:
        result.passed.append("No AI-flagged phrases detected")

    # ── Date consistency ───────────────────────────────────────────
    # Check for mixed date formats
    month_year = re.findall(r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}", full_text)
    slash_dates = re.findall(r"\d{1,2}/\d{4}", full_text)
    dash_dates = re.findall(r"\d{4}-\d{2}", full_text)
    formats_used = sum(1 for f in [month_year, slash_dates, dash_dates] if f)
    if formats_used > 1:
        result.warnings.append("Multiple date formats detected — use one consistent format throughout")
    elif formats_used == 1:
        result.passed.append("Date format is consistent")

    # ── Page count ─────────────────────────────────────────────────
    num_pages = len(reader.pages)
    if num_pages > 2:
        result.warnings.append(
            f"Resume is {num_pages} pages — most recruiters prefer 1-2 pages for non-academic roles"
        )
    else:
        result.passed.append(f"Page count OK ({num_pages})")

    # ── Calculate score ────────────────────────────────────────────
    base = 100
    base -= len(result.issues) * 15
    base -= len(result.warnings) * 5
    base += len(result.passed) * 2  # Small bonus for each pass
    result.score = max(0, min(100, base))

    return result


def scan_text(text: str) -> ATSScanResult:
    """Lightweight scan of raw text (no PDF involved)."""
    result = ATSScanResult(plain_text=text)
    text_lower = text.lower()

    found_headings = [h for h in STANDARD_HEADINGS if h in text_lower]
    if len(found_headings) < 3:
        result.warnings.append(f"Only {len(found_headings)} standard headings found")

    ai_flags = scan_for_ai_phrases(text)
    for f in ai_flags:
        level = "issues" if f["severity"] == "high" else "warnings"
        getattr(result, level).append(f"AI phrase: \"{f['phrase']}\" → {f['suggestion']}")

    base = 100 - len(result.issues) * 15 - len(result.warnings) * 5
    result.score = max(0, min(100, base))
    return result
