"""Tests for core ResumeForge services."""
import json
import os
import tempfile

import pytest

# ── AI Detector Tests ──────────────────────────────────────────────

from utils.ai_detector import scan_for_ai_phrases, strip_invisible_unicode, clean_text_for_pdf


class TestAIDetector:
    def test_detects_high_severity_words(self):
        text = "This role delves into the intricate realm of data science."
        flags = scan_for_ai_phrases(text)
        phrases = {f["phrase"] for f in flags}
        assert "delve" in phrases or "delves" in phrases  # "delve" substring match
        assert "intricate" in phrases
        assert "realm" in phrases

    def test_detects_chatgpt_cliches(self):
        text = "Spearheaded a cross-functional initiative leveraging cutting-edge AI."
        flags = scan_for_ai_phrases(text)
        phrases = {f["phrase"] for f in flags}
        assert "spearheaded" in phrases
        assert "cutting-edge" in phrases

    def test_clean_text(self):
        text = "Hello\u200bWorld\u200c!\ufeff"
        cleaned = strip_invisible_unicode(text)
        assert cleaned == "HelloWorld!"

    def test_no_false_positives_on_normal_text(self):
        text = "Built an ML pipeline that reduced inference time from 12s to 0.8s for 1,847 daily users."
        flags = scan_for_ai_phrases(text)
        assert len(flags) == 0

    def test_clean_text_for_pdf_normalizes_whitespace(self):
        text = "Hello   World\n\n\n\nTest"
        result = clean_text_for_pdf(text)
        assert "   " not in result
        assert "\n\n\n" not in result


# ── PDF Sanitizer Tests ────────────────────────────────────────────

class TestPDFSanitizer:
    def test_sanitize_strips_metadata(self):
        """Create a minimal PDF with ReportLab, sanitize it, verify metadata."""
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from services.pdf_sanitizer import sanitize_pdf, get_metadata_report

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            c = canvas.Canvas(f.name, pagesize=letter)
            c.drawString(100, 700, "Test Resume Content")
            c.save()
            original_path = f.name

        sanitized_path = original_path.replace(".pdf", "_clean.pdf")
        try:
            sanitize_pdf(original_path, sanitized_path)
            report = get_metadata_report(sanitized_path)
            # Creator should be overwritten to Word
            assert "microsoft" in report["creator"].lower() or "word" in report["creator"].lower()
            assert report["text_selectable"] is True
        finally:
            os.unlink(original_path)
            if os.path.exists(sanitized_path):
                os.unlink(sanitized_path)


# ── ATS Scanner Tests ──────────────────────────────────────────────

class TestATSScanner:
    def test_scan_good_pdf(self):
        """A well-formed PDF should score high."""
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
        from services.ats_scanner import scan_pdf

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            doc = SimpleDocTemplate(
                f.name, pagesize=letter,
                creator="Microsoft Word",
                producer="Microsoft Word for Microsoft 365",
            )
            styles = getSampleStyleSheet()
            story = [
                Paragraph("John Doe", styles["Title"]),
                Paragraph("john@email.com | 555-123-4567", styles["Normal"]),
                Paragraph("Experience", styles["Heading1"]),
                Paragraph("Built ML pipeline that reduced costs by 23%", styles["Normal"]),
                Paragraph("Education", styles["Heading1"]),
                Paragraph("BS Computer Science, University of Utah, 2025", styles["Normal"]),
                Paragraph("Skills", styles["Heading1"]),
                Paragraph("Python, SQL, TensorFlow, PyTorch", styles["Normal"]),
            ]
            doc.build(story)
            path = f.name

        try:
            result = scan_pdf(path)
            assert result.score >= 60
            assert any("extractable" in p.lower() for p in result.passed)
            assert any("email" in p.lower() for p in result.passed)
        finally:
            os.unlink(path)

    def test_scan_flags_ai_metadata(self):
        """PDF with ChatGPT in metadata should be flagged."""
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from pypdf import PdfReader, PdfWriter
        from services.ats_scanner import scan_pdf

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            c = canvas.Canvas(f.name, pagesize=letter)
            c.drawString(100, 700, "Experience\nSkills\nEducation\ntest@email.com 555-123-4567")
            c.save()
            path = f.name

        # Inject suspicious metadata
        reader = PdfReader(path)
        writer = PdfWriter()
        for p in reader.pages:
            writer.add_page(p)
        writer.add_metadata({"/Creator": "ChatGPT", "/Producer": "OpenAI"})
        with open(path, "wb") as f:
            writer.write(f)

        try:
            result = scan_pdf(path)
            metadata_issues = [i for i in result.issues if "chatgpt" in i.lower() or "openai" in i.lower()]
            assert len(metadata_issues) > 0
        finally:
            os.unlink(path)

    def test_scan_text_mode(self):
        from services.ats_scanner import scan_text
        result = scan_text(
            "Summary\nExperience\nI spearheaded innovative initiatives in the dynamic realm of AI.\nEducation\nSkills"
        )
        # Should flag AI phrases
        all_text = " ".join(result.issues + result.warnings)
        assert "realm" in all_text.lower() or "spearheaded" in all_text.lower()


# ── Experience Matcher Tests ───────────────────────────────────────

class TestExperienceMatcher:
    def test_format_matched_for_prompt(self):
        from services.experience_matcher import format_matched_for_prompt

        matched = {
            "work": [
                {
                    "job_title": "Data Scientist",
                    "company": "Acme Corp",
                    "start_date": "2023-01",
                    "end_date": None,
                    "bullets": ["Built NLP pipeline", "Reduced churn by 15%"],
                    "technologies": ["Python", "PyTorch"],
                }
            ],
            "projects": [],
            "education": [
                {
                    "degree": "MS Computer Science",
                    "institution": "University of Utah",
                    "graduation_date": "2023-05",
                }
            ],
            "skills": [{"category": "Languages", "items": ["Python", "SQL", "R"]}],
            "certs": [],
            "accomplishments": [],
        }
        text = format_matched_for_prompt(matched)
        assert "Data Scientist" in text
        assert "Acme Corp" in text
        assert "Python" in text
        assert "MS Computer Science" in text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
