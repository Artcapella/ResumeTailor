# ResumeForge — Claude Code Development Instructions

## Project Overview

ResumeForge is a local-first AI-powered job application pipeline. It uses a locally-running Qwen3-8B model (via Ollama) to generate ATS-optimized resumes and cover letters as tagged PDFs. The user pastes a job listing, the app researches the company, matches the user's experience database, and produces tailored documents.

**Tech Stack:**
- Backend: Python 3.11+ / FastAPI / Uvicorn
- Frontend: React 18 + Vite + TailwindCSS
- LLM: Qwen3-8B via Ollama (localhost:11434, OpenAI-compatible API)
- Database: TinyDB (JSON-based, file-backed, no server needed)
- PDF Generation: ReportLab (tagged PDF/UA with forensic sanitization)
- Web Search: DuckDuckGo Search (ddgs library, no API key)
- Queue: Python asyncio task queue (in-process, no Redis/Celery needed)

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  React Frontend                  │
│  (Job input, queue manager, preview, settings)   │
└────────────────────┬────────────────────────────┘
                     │ HTTP / SSE
┌────────────────────▼────────────────────────────┐
│               FastAPI Backend                    │
│                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Job      │ │ Queue    │ │ Experience DB    │ │
│  │ Analyzer │ │ Manager  │ │ (TinyDB/JSON)    │ │
│  └────┬─────┘ └────┬─────┘ └────────┬─────────┘ │
│       │             │                │           │
│  ┌────▼─────────────▼────────────────▼─────────┐ │
│  │           Generation Pipeline               │ │
│  │                                             │ │
│  │  1. Parse JD → extract requirements         │ │
│  │  2. Web search → company context            │ │
│  │  3. Match experience → select entries       │ │
│  │  4. Detect hiring persona                   │ │
│  │  5. Gap analysis                            │ │
│  │  6. Generate resume text (LLM + thinking)   │ │
│  │  7. Generate cover letter (if toggled)       │ │
│  │  8. Render to tagged PDF                    │ │
│  │  9. Forensic sanitization                   │ │
│  │  10. ATS scan validation                    │ │
│  └─────────────────────────────────────────────┘ │
│                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Ollama   │ │ DuckDuck │ │ PDF Generator    │ │
│  │ Client   │ │ Go Search│ │ (ReportLab)      │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
└──────────────────────────────────────────────────┘
```

---

## File Structure to Create

```
resumeforge/
├── backend/
│   ├── requirements.txt
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app, CORS, lifespan
│   │   ├── routes_generate.py         # POST /generate, GET /queue, SSE /stream
│   │   ├── routes_experience.py       # CRUD for experience database
│   │   ├── routes_templates.py        # Template listing and preview
│   │   ├── routes_settings.py         # LinkedIn, default resume, preferences
│   │   └── routes_scan.py             # ATS scan simulator endpoint
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_client.py             # Ollama API wrapper with thinking mode
│   │   ├── job_analyzer.py           # Parse JD, extract requirements, persona detect
│   │   ├── web_searcher.py           # DuckDuckGo search for company research
│   │   ├── experience_matcher.py     # Match DB entries to JD requirements
│   │   ├── gap_analyzer.py           # Skill gap analysis and suggestions
│   │   ├── resume_generator.py       # Orchestrate resume generation
│   │   ├── cover_letter_generator.py # Orchestrate cover letter generation
│   │   ├── pdf_renderer.py           # ReportLab tagged PDF generation
│   │   ├── pdf_sanitizer.py          # Forensic cleanup (metadata, unicode, etc.)
│   │   ├── ats_scanner.py            # ATS compatibility checker
│   │   ├── queue_manager.py          # Async generation queue
│   │   └── linkedin_service.py       # LinkedIn data import/parsing
│   ├── models/
│   │   ├── __init__.py
│   │   ├── experience.py             # Pydantic models for experience entries
│   │   ├── job.py                    # Job description model
│   │   ├── generation.py             # Generation request/response models
│   │   └── settings.py               # App settings model
│   ├── prompts/
│   │   ├── job_analysis.txt          # System prompt for JD analysis
│   │   ├── resume_generation.txt     # System prompt for resume writing
│   │   ├── cover_letter.txt          # System prompt for cover letter
│   │   ├── persona_detection.txt     # Prompt for hiring persona classification
│   │   ├── humanizer.txt             # Post-processing prompt to de-AI-ify text
│   │   └── outreach_message.txt      # LinkedIn/email outreach drafting
│   ├── templates/
│   │   ├── resume_standard.html      # Single-column ATS-friendly resume template
│   │   ├── resume_technical.html     # Tech-focused with projects section
│   │   ├── resume_academic.html      # CV-style with publications
│   │   ├── cover_letter_standard.html
│   │   └── cover_letter_startup.html
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── text_sanitizer.py         # Strip zero-width chars, normalize unicode
│   │   ├── keyword_extractor.py      # Extract keywords from JD text
│   │   ├── ai_detector.py            # Self-check for AI-sounding phrases
│   │   └── file_helpers.py           # File I/O utilities
│   └── data/                          # Runtime data directory
│       ├── db.json                    # TinyDB database file
│       ├── default_resume.pdf         # User's uploaded resume
│       └── linkedin_export/           # LinkedIn data export files
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── components/
│       │   ├── JobInput.jsx           # Job description paste + notes
│       │   ├── GenerateControls.jsx   # Toggle resume/CL, template picker
│       │   ├── QueuePanel.jsx         # Queue status sidebar
│       │   ├── PreviewPane.jsx        # Generated document preview
│       │   ├── GapAnalysis.jsx        # Skill gap visualization
│       │   ├── ATSScanner.jsx         # ATS scan results
│       │   ├── ThinkingPanel.jsx      # AI reasoning display (collapsible)
│       │   ├── ExperienceEditor.jsx   # CRUD for experience database
│       │   ├── TemplateGallery.jsx    # Template browser with previews
│       │   ├── SettingsPanel.jsx      # LinkedIn, prefs, default resume
│       │   └── ApplicationTracker.jsx # Track submitted applications
│       ├── pages/
│       │   ├── GeneratePage.jsx       # Main generation workflow
│       │   ├── DatabasePage.jsx       # Experience database management
│       │   ├── TemplatesPage.jsx      # Template management
│       │   └── SettingsPage.jsx       # App settings
│       ├── utils/
│       │   ├── api.js                 # Fetch wrapper for backend API
│       │   └── formatters.js          # Date, text formatting helpers
│       └── styles/
│           └── globals.css            # Tailwind imports + custom styles
├── data/                              # User data (gitignored)
│   ├── templates/                     # Custom user templates
│   ├── exports/                       # Final PDF outputs
│   └── .gitkeep
├── tests/
│   ├── test_job_analyzer.py
│   ├── test_ats_scanner.py
│   ├── test_pdf_sanitizer.py
│   └── test_experience_matcher.py
├── docs/
│   ├── HUMAN_INSTRUCTIONS.md
│   └── CLAUDE_CODE_INSTRUCTIONS.md
├── .gitignore
├── .env.example
└── README.md
```

---

## Critical Implementation Details

### 1. Ollama LLM Client (`services/llm_client.py`)

Use the OpenAI-compatible API at `http://localhost:11434/v1/chat/completions`.

**Qwen3 thinking mode**: Qwen3-8B supports a built-in "thinking" mode. Enable it by including `/think` in the user message or by setting the system prompt to request chain-of-thought reasoning. The model wraps its reasoning in `<think>...</think>` tags before producing the final answer.

```python
import httpx
import json

class OllamaClient:
    def __init__(self, base_url="http://localhost:11434"):
        self.base_url = base_url
        self.model = "qwen3:8b"
    
    async def generate(self, system_prompt: str, user_prompt: str, 
                       enable_thinking: bool = True) -> dict:
        """Generate with optional thinking mode.
        Returns {"thinking": str, "response": str}
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 8192,
                    "stream": False
                }
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
        
        # Parse thinking tags if present
        thinking = ""
        response = content
        if "<think>" in content and "</think>" in content:
            think_start = content.index("<think>") + 7
            think_end = content.index("</think>")
            thinking = content[think_start:think_end].strip()
            response = content[think_end + 8:].strip()
        
        return {"thinking": thinking, "response": response}
    
    async def generate_stream(self, system_prompt: str, user_prompt: str):
        """Stream generation for SSE. Yields chunks."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        async with httpx.AsyncClient(timeout=300.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 8192,
                    "stream": True
                }
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: ") and line != "data: [DONE]":
                        chunk = json.loads(line[6:])
                        delta = chunk["choices"][0].get("delta", {})
                        if "content" in delta:
                            yield delta["content"]
```

### 2. Generation Pipeline (`services/resume_generator.py`)

The pipeline must execute these steps IN ORDER:

```python
async def generate_application(job_text: str, user_notes: str, 
                                 generate_resume: bool, generate_cover_letter: bool,
                                 template_id: str | None = None) -> GenerationResult:
    # Step 1: Analyze job description
    # Use LLM with thinking to extract: role, requirements, nice-to-haves,
    # company name, team context, seniority level, required keywords
    jd_analysis = await job_analyzer.analyze(job_text)
    
    # Step 2: Web search for company context
    # Search: "{company_name} engineering culture", "{company_name} tech stack",
    # "{company_name} glassdoor reviews data science"
    company_context = await web_searcher.research_company(jd_analysis.company_name)
    
    # Step 3: Detect hiring persona
    # Based on JD language + company research, classify the likely reviewer
    persona = await job_analyzer.detect_persona(jd_analysis, company_context)
    
    # Step 4: Match experience entries
    # Score each DB entry against JD requirements, select top matches
    matched_experience = await experience_matcher.match(jd_analysis)
    
    # Step 5: Gap analysis
    # Compare JD requirements vs matched experience, identify gaps and bridges
    gaps = await gap_analyzer.analyze(jd_analysis, matched_experience)
    
    # Step 6: Select template
    # Auto-select based on field/persona or use user's choice
    template = select_template(jd_analysis, persona, template_id)
    
    # Step 7: Generate resume content
    # LLM with full context: JD analysis + company research + matched experience
    # + persona + gaps + user notes
    # CRITICAL: prompt must enforce human-like tone, no AI clichés,
    # natural keyword integration, quantified achievements
    resume_content = await generate_resume_text(
        jd_analysis, company_context, persona, matched_experience, gaps, user_notes
    )
    
    # Step 8: Generate cover letter (if requested)
    cover_letter_content = None
    if generate_cover_letter:
        cover_letter_content = await generate_cover_letter_text(
            jd_analysis, company_context, persona, matched_experience, user_notes
        )
    
    # Step 9: Humanize pass
    # Run output through AI-cliché detector, flag and fix issues
    resume_content = await humanize(resume_content)
    if cover_letter_content:
        cover_letter_content = await humanize(cover_letter_content)
    
    # Step 10: Render to PDF
    resume_pdf = await pdf_renderer.render_resume(resume_content, template)
    cover_letter_pdf = None
    if cover_letter_content:
        cover_letter_pdf = await pdf_renderer.render_cover_letter(cover_letter_content, template)
    
    # Step 11: Forensic sanitization
    resume_pdf = await pdf_sanitizer.sanitize(resume_pdf)
    if cover_letter_pdf:
        cover_letter_pdf = await pdf_sanitizer.sanitize(cover_letter_pdf)
    
    # Step 12: ATS validation scan
    ats_results = await ats_scanner.scan(resume_pdf)
    
    return GenerationResult(
        resume_pdf=resume_pdf,
        cover_letter_pdf=cover_letter_pdf,
        jd_analysis=jd_analysis,
        gaps=gaps,
        ats_results=ats_results,
        thinking_log=...  # collected from all LLM calls
    )
```

### 3. PDF Generation (`services/pdf_renderer.py`)

**CRITICAL ATS REQUIREMENTS:**

```python
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register ATS-safe fonts
# Ship Calibri or use Liberation Sans (free equivalent)
# pdfmetrics.registerFont(TTFont('Calibri', 'calibri.ttf'))

def create_resume_pdf(content: dict, output_path: str):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch,
        leftMargin=0.75*inch,
        rightMargin=0.75*inch,
        # IMPORTANT: Set metadata to look like Word-generated
        title="",
        author="",
        subject="",
        creator="Microsoft Word",
        producer="Microsoft Word"
    )
    # ... build story with single-column layout
    # Use only: Paragraph, Spacer, HRFlowable
    # NO tables for layout (only for actual tabular data)
    # Standard heading names: "Summary", "Experience", "Education", 
    #                          "Skills", "Projects", "Certifications"
```

### 4. PDF Sanitizer (`services/pdf_sanitizer.py`)

```python
import re
from pypdf import PdfReader, PdfWriter

def sanitize_pdf(input_path: str, output_path: str):
    """Deep forensic cleaning of generated PDF."""
    reader = PdfReader(input_path)
    writer = PdfWriter()
    
    for page in reader.pages:
        writer.add_page(page)
    
    # 1. Strip/replace metadata
    writer.add_metadata({
        '/Creator': 'Microsoft Word',
        '/Producer': 'Microsoft Word for Microsoft 365',
        '/Title': '',
        '/Author': '',
        '/Subject': '',
        '/Keywords': '',
        '/CreationDate': '',  # Or set to realistic timestamp
        '/ModDate': ''
    })
    
    with open(output_path, 'wb') as f:
        writer.write(f)

def strip_invisible_unicode(text: str) -> str:
    """Remove zero-width and invisible Unicode characters that AI tools embed."""
    # Zero-width space, zero-width non-joiner, zero-width joiner,
    # word joiner, zero-width no-break space (BOM), 
    # left-to-right/right-to-left marks, invisible separators
    invisible_chars = re.compile(
        '[\u200b\u200c\u200d\u2060\ufeff\u200e\u200f'
        '\u2061\u2062\u2063\u2064'  # invisible math operators
        '\u180e'  # Mongolian vowel separator
        '\u00ad'  # soft hyphen
        '\u034f'  # combining grapheme joiner
        '\u17b4\u17b5'  # Khmer invisible chars
        '\ufff0-\ufff8'  # specials
        ']'
    )
    return invisible_chars.sub('', text)
```

### 5. AI Cliché Detector (`utils/ai_detector.py`)

```python
# Words and phrases that flag AI-generated content
AI_FLAGGED_WORDS = {
    # Stanford-identified top flags
    "realm", "intricate", "showcasing", "pivotal", "delve",
    # Common ChatGPT-isms
    "spearheaded", "leveraged", "orchestrated", "synergized",
    "cutting-edge", "state-of-the-art", "groundbreaking",
    "results-driven", "proven track record", "seasoned professional",
    "passionate about", "thrilled to", "excited to announce",
    # Connector overuse
    "furthermore", "moreover", "in addition to", "consequently",
    "it is worth noting", "it bears mentioning",
    # Corporate buzzwords
    "synergy", "paradigm shift", "holistic approach",
    "cross-functional", "stakeholder alignment",
    "mission-critical", "best-in-class",
    # Filler phrases
    "in today's fast-paced", "in an ever-evolving",
    "dynamic environment", "thought leader",
}

REPLACEMENT_MAP = {
    "spearheaded": ["led", "ran", "headed", "drove"],
    "leveraged": ["used", "applied", "drew on"],
    "orchestrated": ["coordinated", "organized", "managed"],
    "utilize": ["use"],
    "facilitate": ["help", "support", "enable"],
    "innovative": ["new", "novel", "original"],
    "robust": ["strong", "solid", "reliable"],
}

def scan_for_ai_phrases(text: str) -> list[dict]:
    """Return list of flagged phrases with positions and suggestions."""
    findings = []
    text_lower = text.lower()
    for phrase in AI_FLAGGED_WORDS:
        if phrase in text_lower:
            findings.append({
                "phrase": phrase,
                "severity": "high" if phrase in {"realm","intricate","showcasing","pivotal","delve"} else "medium",
                "suggestion": REPLACEMENT_MAP.get(phrase, ["rephrase in plain language"])[0]
            })
    return findings
```

### 6. Queue Manager (`services/queue_manager.py`)

```python
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid

class JobStatus(str, Enum):
    QUEUED = "queued"
    ANALYZING = "analyzing"
    RESEARCHING = "researching"
    GENERATING = "generating"
    RENDERING = "rendering"
    COMPLETE = "complete"
    FAILED = "failed"

@dataclass
class QueueItem:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    job_text: str = ""
    user_notes: str = ""
    generate_resume: bool = True
    generate_cover_letter: bool = True
    template_id: Optional[str] = None
    status: JobStatus = JobStatus.QUEUED
    progress_message: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    result: Optional[dict] = None
    error: Optional[str] = None

class QueueManager:
    def __init__(self):
        self.queue: list[QueueItem] = []
        self.current: Optional[QueueItem] = None
        self._processing = False
        self._lock = asyncio.Lock()
    
    async def add(self, item: QueueItem) -> str:
        self.queue.append(item)
        if not self._processing:
            asyncio.create_task(self._process_queue())
        return item.id
    
    async def _process_queue(self):
        async with self._lock:
            if self._processing:
                return
            self._processing = True
        
        while self.queue:
            self.current = self.queue.pop(0)
            try:
                # Import here to avoid circular deps
                from services.resume_generator import generate_application
                
                self.current.status = JobStatus.ANALYZING
                result = await generate_application(
                    self.current.job_text,
                    self.current.user_notes,
                    self.current.generate_resume,
                    self.current.generate_cover_letter,
                    self.current.template_id,
                    progress_callback=self._update_progress
                )
                self.current.status = JobStatus.COMPLETE
                self.current.result = result
            except Exception as e:
                self.current.status = JobStatus.FAILED
                self.current.error = str(e)
        
        self._processing = False
        self.current = None
    
    async def _update_progress(self, status: JobStatus, message: str):
        if self.current:
            self.current.status = status
            self.current.progress_message = message
    
    def get_status(self) -> dict:
        return {
            "current": self.current.__dict__ if self.current else None,
            "queue": [item.__dict__ for item in self.queue],
            "queue_length": len(self.queue)
        }
```

### 7. Experience Database (`models/experience.py` + TinyDB)

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

class WorkExperience(BaseModel):
    id: Optional[int] = None
    job_title: str
    company: str
    start_date: str  # "YYYY-MM" format
    end_date: Optional[str] = None  # None = current
    location: Optional[str] = None
    bullets: list[str]  # User's OWN words, specific achievements
    technologies: list[str] = []
    
class Project(BaseModel):
    id: Optional[int] = None
    name: str
    description: str
    technologies: list[str]
    outcomes: list[str]  # Quantified results
    github_url: Optional[str] = None
    date: Optional[str] = None

class Education(BaseModel):
    id: Optional[int] = None
    degree: str
    institution: str
    graduation_date: str
    gpa: Optional[float] = None
    relevant_coursework: list[str] = []
    honors: list[str] = []

class Skill(BaseModel):
    id: Optional[int] = None
    category: str  # "Languages", "Frameworks", "Cloud", "Tools", etc.
    items: list[str]

class Certification(BaseModel):
    id: Optional[int] = None
    name: str
    issuer: str
    date: Optional[str] = None
    credential_id: Optional[str] = None

class Accomplishment(BaseModel):
    id: Optional[int] = None
    title: str
    description: str
    date: Optional[str] = None
    category: str  # "Publication", "Award", "Talk", "Open Source", etc.
```

### 8. Web Search Service (`services/web_searcher.py`)

```python
from duckduckgo_search import DDGS

class WebSearcher:
    def __init__(self):
        self.ddgs = DDGS()
    
    async def research_company(self, company_name: str) -> dict:
        """Research company for resume tailoring context."""
        results = {}
        
        queries = [
            f"{company_name} engineering team culture values",
            f"{company_name} tech stack data science",
            f"{company_name} recent news 2025 2026",
            f"{company_name} glassdoor data scientist interview",
        ]
        
        for query in queries:
            try:
                search_results = list(self.ddgs.text(query, max_results=3))
                results[query] = [
                    {"title": r["title"], "body": r["body"], "url": r["href"]}
                    for r in search_results
                ]
            except Exception:
                results[query] = []
        
        return results
    
    async def search_role_insights(self, role_title: str, company: str) -> list:
        """Find what successful applicants for similar roles emphasize."""
        query = f"{role_title} {company} resume tips interview"
        try:
            return list(self.ddgs.text(query, max_results=5))
        except Exception:
            return []
```

### 9. Prompt Engineering (Critical)

**The prompts are the most important part of this app.** They must enforce:

1. **Human tone**: No corporate jargon, no AI clichés, direct and genuine voice
2. **Keyword integration**: Mirror exact JD terms naturally within achievement bullets
3. **Quantification**: Every bullet must have a number (%, $, time saved, users served)
4. **First-person authenticity**: Use "I" in cover letters, maintain user's voice
5. **Persona adaptation**: Adjust formality/focus based on detected hiring persona

Example resume generation prompt (`prompts/resume_generation.txt`):

```
You are writing a resume for a real person applying to a specific job. Your output will be submitted directly to an Applicant Tracking System and then read by a human hiring manager.

ABSOLUTE RULES:
1. NEVER use these words: realm, intricate, showcasing, pivotal, delve, spearheaded, leveraged, orchestrated, synergy, cutting-edge, passionate, thrilled, innovative, robust, utilize, facilitate, holistic, paradigm, best-in-class, thought leader, dynamic environment
2. NEVER start bullets with "Responsible for" — start with action verbs: built, created, designed, reduced, increased, analyzed, deployed, automated, migrated
3. Every achievement bullet MUST contain a specific number (percentage, dollar amount, time metric, user count, team size). Use non-round numbers for authenticity: "47%" not "50%", "1,847 users" not "2,000 users"
4. Use the EXACT keywords from the job description, but embed them naturally in achievement context. Never list them in isolation.
5. Write in a plain, direct style. Imagine you're explaining your work to a smart colleague over coffee, not writing a press release.
6. Include both the acronym AND full form of technical terms on first use: "Natural Language Processing (NLP)"
7. Do NOT invent experiences. Only rephrase and organize what the user has provided.
8. Match the job title format from the JD — if they say "Machine Learning Engineer", use that exact phrase, not "ML Engineer" or "AI Engineer"

FORMAT:
- Single column layout
- Standard section headings: Summary, Experience, Skills, Projects, Education
- Reverse chronological order
- 3-5 bullets per role, each 1-2 lines
- Skills grouped by category, no ratings or bars

CONTEXT:
{persona_instructions}
{jd_analysis}
{company_context}
{matched_experience}
{gap_analysis}
{user_notes}
```

### 10. ATS Scanner (`services/ats_scanner.py`)

```python
import re
from pypdf import PdfReader

class ATSScanner:
    STANDARD_HEADINGS = {
        "summary", "professional summary", "objective",
        "experience", "work experience", "professional experience",
        "education", "skills", "technical skills", 
        "projects", "certifications", "publications",
        "awards", "honors", "volunteer"
    }
    
    def scan(self, pdf_path: str) -> dict:
        reader = PdfReader(pdf_path)
        results = {
            "score": 0,
            "issues": [],
            "warnings": [],
            "passed": [],
            "plain_text": "",
            "keyword_density": {},
        }
        
        # Extract all text
        full_text = ""
        for page in reader.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"
        results["plain_text"] = full_text
        
        # Check 1: Text is extractable
        if not full_text.strip():
            results["issues"].append("CRITICAL: No text could be extracted. PDF may be image-based.")
            return results
        results["passed"].append("Text is extractable")
        
        # Check 2: Standard headings present
        text_lower = full_text.lower()
        found_headings = [h for h in self.STANDARD_HEADINGS if h in text_lower]
        if len(found_headings) < 3:
            results["issues"].append(f"Only {len(found_headings)} standard headings found. Use: Experience, Education, Skills")
        else:
            results["passed"].append(f"{len(found_headings)} standard headings found")
        
        # Check 3: Contact info in body (not header/footer)
        first_page_text = reader.pages[0].extract_text() or ""
        has_email = bool(re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', first_page_text))
        has_phone = bool(re.search(r'[\(]?\d{3}[\)]?[-.\s]?\d{3}[-.\s]?\d{4}', first_page_text))
        if not has_email:
            results["warnings"].append("No email found in extractable text")
        if not has_phone:
            results["warnings"].append("No phone number found in extractable text")
        
        # Check 4: File size
        import os
        file_size = os.path.getsize(pdf_path)
        if file_size > 2 * 1024 * 1024:
            results["issues"].append(f"File size ({file_size/1024/1024:.1f} MB) exceeds 2 MB limit")
        
        # Check 5: Metadata cleanliness
        meta = reader.metadata
        if meta:
            creator = str(meta.get('/Creator', '')).lower()
            producer = str(meta.get('/Producer', '')).lower()
            suspicious = ['chatgpt', 'openai', 'anthropic', 'reportlab', 'latex', 'claude']
            for s in suspicious:
                if s in creator or s in producer:
                    results["issues"].append(f"Metadata contains '{s}' — will be flagged as AI-generated")
        
        # Check 6: AI phrase detection
        from utils.ai_detector import scan_for_ai_phrases
        ai_flags = scan_for_ai_phrases(full_text)
        if ai_flags:
            for flag in ai_flags:
                results["warnings"].append(
                    f"AI-flagged phrase: '{flag['phrase']}' — suggest: {flag['suggestion']}"
                )
        
        # Check 7: Date consistency
        dates = re.findall(r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}|\d{1,2}/\d{4}|\d{4})', full_text)
        if len(set(type_of_date(d) for d in dates)) > 1:
            results["warnings"].append("Inconsistent date formats detected")
        
        # Calculate score
        base_score = 100
        base_score -= len(results["issues"]) * 15
        base_score -= len(results["warnings"]) * 5
        results["score"] = max(0, min(100, base_score))
        
        return results
```

### 11. Frontend Key Components

**Use Vite + React 18 + TailwindCSS.** The frontend should be clean, functional, and not over-designed. Key pages:

**GeneratePage.jsx** — Main workflow:
- Left panel: Job description textarea (large), notes textarea, toggles for resume/CL
- Right panel: Template selector (dropdown or thumbnail grid)
- Bottom: "Generate" button (disabled while queue is running) + "Add to Queue" button
- After generation: tabbed view with Preview / Gap Analysis / ATS Scan / AI Reasoning

**DatabasePage.jsx** — Experience CRUD:
- Accordion or tabbed sections for Work, Projects, Education, Skills, Certs, Accomplishments
- Inline editing with auto-save
- Import from LinkedIn export button
- "Preview as Resume" to see how entries would render

**Settings Page** — LinkedIn URL, default resume upload, model selection, output preferences

### 12. API Routes Summary

```
POST   /api/generate              # Start generation (or add to queue)
GET    /api/queue                  # Get queue status
GET    /api/queue/{id}/stream      # SSE stream for generation progress
GET    /api/queue/{id}/result      # Get completed result
DELETE /api/queue/{id}             # Cancel queued item

GET    /api/experience             # List all experience entries
POST   /api/experience/{type}      # Add entry (type = work|project|education|skill|cert|accomplishment)
PUT    /api/experience/{type}/{id} # Update entry
DELETE /api/experience/{type}/{id} # Delete entry
POST   /api/experience/import      # Import from LinkedIn export

GET    /api/templates              # List available templates
GET    /api/templates/{id}/preview # Preview template with sample data

POST   /api/scan                   # Run ATS scan on uploaded PDF
POST   /api/scan/text              # Run ATS scan on raw text

GET    /api/settings               # Get app settings
PUT    /api/settings               # Update settings
POST   /api/settings/resume        # Upload default resume
POST   /api/settings/linkedin      # Upload LinkedIn export or set URL

GET    /api/health                 # Health check (is Ollama running?)
```

---

## Build Order (Recommended)

Phase 1 — Foundation:
1. Backend scaffolding (FastAPI app, CORS, health check)
2. TinyDB setup + experience CRUD routes
3. Ollama client with thinking mode
4. Basic job analyzer (JD parsing)

Phase 2 — Core Pipeline:
5. Experience matcher
6. Web search service
7. Resume generation prompt + pipeline
8. Cover letter generation
9. PDF renderer (ReportLab, tagged, ATS-compatible)
10. PDF sanitizer (metadata strip, unicode clean)

Phase 3 — Quality:
11. AI cliché detector + humanizer pass
12. ATS scanner
13. Gap analyzer
14. Persona detector

Phase 4 — Frontend:
15. Vite + React scaffolding
16. GeneratePage (job input + generate + preview)
17. DatabasePage (experience CRUD)
18. Queue system (backend queue manager + frontend queue panel)
19. Settings page (LinkedIn, defaults)

Phase 5 — Polish:
20. Template gallery
21. Application tracker
22. SSE streaming for generation progress
23. Outreach message generator
24. Testing

---

## Environment Variables (`.env`)

```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
DATA_DIR=./data
EXPORTS_DIR=./data/exports
DB_PATH=./data/db.json
DEFAULT_RESUME_PATH=./data/default_resume.pdf
LINKEDIN_PROFILE_URL=
```

---

## Testing Strategy

- **Unit tests**: Job analyzer parsing, keyword extraction, AI detector, PDF sanitizer
- **Integration tests**: Full pipeline with mock LLM responses (use a small test prompt)
- **ATS validation**: Generate sample resumes and verify parsability with plain-text extraction
- **AI detection test**: Run generated text through self-checker, verify no flagged phrases remain

---

## Important Caveats to Communicate to Claude Code

1. **Never use tables for layout in PDFs** — only for actual tabular data. ATS parsers break on layout tables.
2. **Always embed fonts in PDFs** — don't rely on system fonts being available on the parser's side.
3. **The LLM prompt is the heart of quality** — spend significant effort crafting and iterating on prompts. Test them manually in Ollama before wiring them up.
4. **Qwen3-8B thinking tags are `<think>...</think>`** — parse them out of the response and surface them in the UI separately.
5. **DuckDuckGo search has no API key** — but rate-limit your calls (max 2-3 per generation). Cache results per company name.
6. **TinyDB is file-locked** — wrap writes in proper error handling. For this single-user app, this is fine.
7. **ReportLab's `creator` metadata defaults to "ReportLab"** — you MUST override this to "Microsoft Word" in every PDF.
8. **PDF/UA tagging in ReportLab is limited** — use `SimpleDocTemplate` with proper heading styles. For full PDF/UA compliance, consider a post-processing step with `pikepdf` to add structure tags.
9. **The humanizer prompt should be a SEPARATE LLM call** — don't try to generate and humanize in one pass. Generate first (with keyword optimization), then humanize (removing AI artifacts while preserving keywords).
10. **Web search results should be summarized by the LLM before being fed into the resume prompt** — raw search snippets are noisy and waste context window.
