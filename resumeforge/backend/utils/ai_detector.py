"""Detect AI-generated phrasing and strip invisible Unicode artifacts."""
from __future__ import annotations

import re

# ── Flagged words/phrases ──────────────────────────────────────────
# Stanford-identified top flags + common ChatGPT-isms + corporate buzzwords
AI_FLAGGED_PHRASES: set[str] = {
    # Stanford top flags
    "realm", "intricate", "showcasing", "pivotal", "delve",
    # ChatGPT action-verb clichés
    "spearheaded", "leveraged", "orchestrated", "synergized",
    "utilized", "facilitated",
    # Adjective inflation
    "cutting-edge", "state-of-the-art", "groundbreaking", "transformative",
    "innovative", "robust", "holistic", "best-in-class",
    # Filler openers
    "results-driven", "proven track record", "seasoned professional",
    "passionate about", "thrilled to", "excited to announce",
    "dynamic environment", "thought leader",
    "in today's fast-paced", "in an ever-evolving",
    # Connector overuse
    "furthermore", "moreover", "consequently",
    "it is worth noting", "it bears mentioning",
    "in addition to this",
    # Corporate buzzwords
    "synergy", "paradigm shift", "cross-functional",
    "stakeholder alignment", "mission-critical",
}

REPLACEMENT_MAP: dict[str, list[str]] = {
    "spearheaded": ["led", "ran", "headed", "drove"],
    "leveraged": ["used", "applied", "drew on"],
    "orchestrated": ["coordinated", "organized", "managed"],
    "utilized": ["used"],
    "facilitated": ["helped", "supported", "enabled"],
    "innovative": ["new", "novel", "original"],
    "robust": ["strong", "solid", "reliable"],
    "cutting-edge": ["modern", "current", "recent"],
    "state-of-the-art": ["modern", "current"],
    "furthermore": ["also", "and"],
    "moreover": ["also", "and"],
    "consequently": ["so", "as a result"],
    "passionate about": ["interested in", "focused on"],
}


def scan_for_ai_phrases(text: str) -> list[dict]:
    """Return flagged phrases with severity and suggested replacements."""
    findings: list[dict] = []
    text_lower = text.lower()
    high_severity = {"realm", "intricate", "showcasing", "pivotal", "delve"}

    for phrase in AI_FLAGGED_PHRASES:
        if phrase in text_lower:
            suggestions = REPLACEMENT_MAP.get(phrase, ["rephrase in plain language"])
            findings.append(
                {
                    "phrase": phrase,
                    "severity": "high" if phrase in high_severity else "medium",
                    "suggestion": suggestions[0] if isinstance(suggestions, list) else suggestions,
                }
            )
    return findings


# ── Invisible Unicode stripping ────────────────────────────────────
_INVISIBLE_RE = re.compile(
    "["
    "\u200b"  # zero-width space
    "\u200c"  # zero-width non-joiner
    "\u200d"  # zero-width joiner
    "\u200e"  # left-to-right mark
    "\u200f"  # right-to-left mark
    "\u2060"  # word joiner
    "\ufeff"  # zero-width no-break space / BOM
    "\u2061-\u2064"  # invisible math operators
    "\u180e"  # Mongolian vowel separator
    "\u00ad"  # soft hyphen
    "\u034f"  # combining grapheme joiner
    "\u17b4\u17b5"  # Khmer invisible chars
    "]"
)


def strip_invisible_unicode(text: str) -> str:
    """Remove zero-width and invisible Unicode characters that LLMs sometimes embed."""
    return _INVISIBLE_RE.sub("", text)


def clean_text_for_pdf(text: str) -> str:
    """Full sanitization pipeline for text before PDF embedding."""
    text = strip_invisible_unicode(text)
    # Normalize whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
