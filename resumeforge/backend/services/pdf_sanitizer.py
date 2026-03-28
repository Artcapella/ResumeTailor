"""Forensic PDF sanitization — strip AI fingerprints from generated PDFs."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def sanitize_pdf(input_path: str, output_path: str | None = None) -> str:
    """Deep-clean a PDF: rewrite metadata, strip suspicious markers.

    Returns the output file path.
    """
    if output_path is None:
        output_path = input_path  # Overwrite in place

    reader = PdfReader(input_path)
    writer = PdfWriter()

    for page in reader.pages:
        writer.add_page(page)

    # ── Replace metadata with Word-like values ─────────────────────
    now = datetime.now().strftime("D:%Y%m%d%H%M%S")
    writer.add_metadata(
        {
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word for Microsoft 365",
            "/Title": "",
            "/Author": "",
            "/Subject": "",
            "/Keywords": "",
            "/CreationDate": now,
            "/ModDate": now,
        }
    )

    # ── Remove XMP metadata if present (can contain tool info) ─────
    # pypdf doesn't expose XMP removal directly, but overwriting
    # the info dict above covers the Document Information Dictionary.
    # For full XMP scrubbing, we'd use pikepdf:
    try:
        import pikepdf

        with pikepdf.open(input_path) as pdf:
            # Delete XMP metadata stream if present
            if "/Metadata" in pdf.Root:
                del pdf.Root["/Metadata"]
            # Also overwrite /Info
            pdf.docinfo["/Creator"] = "Microsoft Word"
            pdf.docinfo["/Producer"] = "Microsoft Word for Microsoft 365"
            pdf.docinfo["/Title"] = ""
            pdf.docinfo["/Author"] = ""
            pdf.save(output_path)
        return output_path
    except ImportError:
        pass

    # Fallback: write with pypdf
    with open(output_path, "wb") as f:
        writer.write(f)

    return output_path


def verify_text_selectable(pdf_path: str) -> bool:
    """Ensure the PDF has selectable/extractable text (not image-based)."""
    reader = PdfReader(pdf_path)
    for page in reader.pages:
        text = page.extract_text()
        if text and len(text.strip()) > 5:
            return True
    return False


def get_metadata_report(pdf_path: str) -> dict:
    """Return current metadata for audit purposes."""
    reader = PdfReader(pdf_path)
    meta = reader.metadata or {}
    return {
        "creator": str(meta.get("/Creator", "")),
        "producer": str(meta.get("/Producer", "")),
        "title": str(meta.get("/Title", "")),
        "author": str(meta.get("/Author", "")),
        "creation_date": str(meta.get("/CreationDate", "")),
        "num_pages": len(reader.pages),
        "file_size_kb": round(Path(pdf_path).stat().st_size / 1024, 1),
        "text_selectable": verify_text_selectable(pdf_path),
    }
