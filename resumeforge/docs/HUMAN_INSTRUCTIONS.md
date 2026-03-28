# ResumeForge — Human Setup & Usage Instructions

## What This App Does

ResumeForge is a local-first, AI-powered job application pipeline. You paste a job listing, the app researches the company, analyzes the role, pulls from your personal experience database, and generates an ATS-optimized resume and cover letter as clean PDFs — all running on your own machine with no data leaving your computer (except optional web searches).

---

## Prerequisites

### Hardware
- **GPU**: Any NVIDIA GPU with ~8+ GB VRAM (RTX 3060, 4060, etc.)
- **RAM**: 16 GB minimum, 32 GB recommended
- **Storage**: ~15 GB free on D: drive for models

### Software to Install Before Starting
1. **Python 3.11+** — https://python.org/downloads
2. **Node.js 18+** — https://nodejs.org
3. **Ollama** — https://ollama.com/download (Windows installer)
4. **Git** — https://git-scm.com/downloads

### Ollama Setup (D: Drive)

By default Ollama stores models in `C:\Users\<you>\.ollama`. To use your D: drive:

1. Open System Environment Variables (Win+R → `sysdm.cpl` → Advanced → Environment Variables)
2. Add a **System variable**:
   - Name: `OLLAMA_MODELS`
   - Value: `D:\ollama_models`
3. Restart Ollama (or reboot)
4. Pull the model:
   ```powershell
   ollama pull qwen3:8b
   ```
   This downloads Qwen3-8B (~5 GB) to D:\ollama_models.

### Verify Ollama is Running
```powershell
curl http://localhost:11434/api/tags
```
You should see JSON with "qwen3:8b" listed.

---

## Installation

```powershell
# Clone or copy the project
cd C:\Projects  # or wherever you keep code
git clone <repo-url> resumeforge
cd resumeforge

# Backend setup
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup
cd ..\frontend
npm install
```

---

## First Run

### 1. Start the Backend
```powershell
cd backend
venv\Scripts\activate
python -m uvicorn api.main:app --reload --port 8000
```

### 2. Start the Frontend
```powershell
cd frontend
npm run dev
```

### 3. Open the App
Navigate to `http://localhost:5173` in your browser.

---

## Setting Up Your Data

### Step 1: Import Your Experience Database

Go to **Settings → Experience Database** in the app. You'll see a form-based editor for adding:

- **Work Experience**: Job title, company, dates, bullet points (write these in YOUR words — the AI will refine, not replace them)
- **Projects**: Name, description, technologies, outcomes with metrics
- **Education**: Degrees, institutions, dates, relevant coursework, GPA (optional)
- **Skills**: Technical skills, soft skills, certifications
- **Accomplishments**: Awards, publications, talks, open-source contributions

**Tips for writing entries:**
- Use specific numbers: "reduced inference time from 12s to 0.8s" not "improved performance"
- Include team sizes: "led a team of 4" or "collaborated with 12-person cross-functional team"
- Name real tools: "built ETL pipeline using Apache Airflow and dbt" not "built data pipeline"
- Write naturally — the AI will format it, but YOUR details are what make it genuine

### Step 2: Upload Your Current Resume

Go to **Settings → Default Resume** and upload your current resume (PDF or DOCX). This serves as a fallback reference and helps maintain consistency.

### Step 3: Link Your LinkedIn (Optional)

Go to **Settings → LinkedIn Integration**. You can either:
- **Paste your LinkedIn profile URL** — the app will use web search to pull public info
- **Upload a LinkedIn data export** — go to LinkedIn → Settings → Get a copy of your data → select "Profile" and "Connections", download the ZIP, and upload it here

### Step 4: Choose Templates

The app ships with several ATS-friendly resume and cover letter templates. Go to **Templates** to preview them. You can also add your own LaTeX/HTML templates in the `data/templates/` folder.

---

## Generating Applications

### Basic Workflow

1. **Paste the Job Listing** — Copy the full text from the job posting into the "Job Description" field
2. **Add Your Notes** — In the "Notes" field, add anything the AI should know:
   - "Emphasize my NLP project from Company X"
   - "I know someone at this company — mention networking"
   - "This is a startup, keep tone energetic"
   - "Don't mention my role at Company Y"
3. **Select Output** — Toggle Resume, Cover Letter, or Both
4. **Choose Template** — Pick from available templates or let the AI auto-select based on the field
5. **Click Generate** — The AI will:
   - Analyze the job description (with thinking/reasoning visible)
   - Research the company via web search
   - Match your experience to requirements
   - Generate a skill-gap analysis
   - Produce the documents
6. **Review & Edit** — The output appears in a preview pane. Make edits directly, then export as PDF.

### Queue System

While one generation is running, click **"Add to Queue"** to prepare the next application:
- Paste the next job listing
- Add notes
- It will auto-start when the current one finishes
- Queue status is visible in the sidebar

### Skill Gap Analysis

After generation, check the **Gap Analysis** tab. It shows:
- **Matched Skills**: Keywords from the JD found in your experience
- **Missing Skills**: Keywords you lack — with suggestions for how to frame adjacent experience
- **Keyword Coverage Score**: Your ATS match percentage
- **Suggestions**: Specific rewording recommendations

### ATS Scan Simulator

Before exporting, use the **ATS Scan** tab to:
- Convert your resume to plain text and check for parsing errors
- Verify all section headings are standard
- Check keyword density and distribution
- Detect any AI-sounding phrases
- Validate PDF structure (tagged, selectable text, clean metadata)

---

## Understanding the AI's Thinking Process

When you click Generate, the Qwen3 model uses its "thinking" mode. You'll see a collapsible "AI Reasoning" panel that shows:

1. **Job Analysis**: What the role actually needs (not just what's listed)
2. **Company Research**: What the web search found about the company culture, tech stack, recent news
3. **Experience Matching**: Which of your experiences best map to each requirement
4. **Strategy**: How to position you — which achievements to lead with, what tone to use
5. **Persona Detection**: Whether the likely hiring manager is technical-auditor, startup-founder, or corporate-VP type

This transparency lets you catch bad assumptions before they become bad resumes.

---

## PDF Output Details

The app generates PDFs with the following ATS-optimization:

- **Single-column layout** with standard section headings
- **Tagged PDF/UA structure** with proper reading order
- **Embedded standard fonts** (Calibri, Arial, or Garamond)
- **Clean metadata**: Creator set to "Microsoft Word", no AI tool fingerprints
- **No invisible Unicode characters** (zero-width spaces, etc. are stripped)
- **Selectable text** throughout (no text-as-image)
- **File size under 500 KB**
- **Filename format**: `FirstName_LastName_Resume.pdf`

---

## Tips for Best Results

1. **Quality over quantity**: A tailored resume gets 10x the response rate of a generic blast
2. **Always review AI output**: The AI is a drafting assistant, not a ghostwriter
3. **Keep your experience database current**: Add new projects and accomplishments as they happen
4. **Use the Notes field liberally**: The more context you give, the better the output
5. **Network alongside applications**: The app can draft outreach messages too
6. **Test with ATS scanners**: Use the built-in scanner, plus external tools like Jobscan's free tier
7. **Track your applications**: Use the built-in tracker to see what's working
8. **Iterate on templates**: If a template consistently gets callbacks, favor it

---

## Folder Structure

```
resumeforge/
├── backend/           # FastAPI server
│   ├── api/           # Route handlers
│   ├── services/      # Business logic (LLM, PDF gen, web search)
│   ├── models/        # Data models
│   ├── templates/     # Jinja2 templates for resume/cover letter HTML
│   ├── prompts/       # LLM prompt templates
│   └── utils/         # Helpers (sanitization, ATS parsing, etc.)
├── frontend/          # React + Vite app
│   └── src/
├── data/              # Your data (gitignored)
│   ├── resumes/       # Generated resumes
│   ├── cover_letters/ # Generated cover letters
│   ├── templates/     # Custom templates
│   └── exports/       # Final PDF outputs
├── tests/             # Test suite
└── docs/              # Documentation
```

---

## Troubleshooting

**"Ollama not found" error**: Make sure Ollama is running (`ollama serve` in a terminal) and accessible at `http://localhost:11434`.

**Slow generation**: Qwen3-8B with thinking mode takes 30–90 seconds depending on GPU. This is normal. The queue system lets you prep the next application while waiting.

**PDF looks wrong**: Check the ATS Scan tab for structural issues. Common fix: switch to a simpler template.

**"Model not found"**: Run `ollama pull qwen3:8b` again. Check that `OLLAMA_MODELS` env var points to D: if that's where you want models stored.

**Web search fails**: The app uses DuckDuckGo for free web search. If it's blocked, the generation will still work but without company research context. You can manually paste company info into the Notes field.
