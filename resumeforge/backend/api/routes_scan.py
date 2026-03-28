"""ATS scan routes — validate PDFs and text for ATS compatibility."""
from __future__ import annotations

import os
import tempfile

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from services.ats_scanner import scan_pdf, scan_text
from services.pdf_sanitizer import get_metadata_report

router = APIRouter()


@router.post("/pdf")
async def scan_uploaded_pdf(file: UploadFile = File(...)):
    """Upload a PDF and run a full ATS compatibility scan."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = scan_pdf(tmp_path)
        metadata = get_metadata_report(tmp_path)
    finally:
        os.unlink(tmp_path)

    return {
        "scan": result.__dict__,
        "metadata": metadata,
    }


class TextScanRequest(BaseModel):
    text: str


@router.post("/text")
async def scan_raw_text(req: TextScanRequest):
    """Run ATS checks on raw text (no PDF involved)."""
    result = scan_text(req.text)
    return result.__dict__


@router.post("/generated/{filename}")
async def scan_generated_file(filename: str):
    """Scan a previously generated PDF by filename."""
    exports_dir = os.getenv("EXPORTS_DIR", "./data/exports")
    pdf_path = os.path.join(exports_dir, filename)

    if not os.path.exists(pdf_path):
        raise HTTPException(404, f"File not found: {filename}")

    result = scan_pdf(pdf_path)
    metadata = get_metadata_report(pdf_path)

    return {
        "scan": result.__dict__,
        "metadata": metadata,
    }
