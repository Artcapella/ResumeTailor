# ResumeForge

Local-first, AI-powered resume and cover letter generation pipeline for data science & ML job applications.

## Features

- **ATS-Optimized Output**: Single-column tagged PDFs with clean metadata, standard headings, embedded fonts
- **Local LLM**: Qwen3-8B via Ollama with thinking mode — all processing on your machine
- **Company Research**: DuckDuckGo web search for company context and culture
- **Skill Gap Analysis**: Identifies missing keywords and suggests how to bridge gaps
- **AI Detection Avoidance**: Built-in cliché detector, humanizer pass, forensic PDF sanitization
- **Queue System**: Prepare multiple applications while one generates
- **LinkedIn Integration**: Import your data export to pre-fill the experience database
- **Persona Detection**: Adjusts tone based on likely reviewer (technical lead vs. startup founder vs. VP)
- **ATS Scan Simulator**: Validates your resume against common ATS parsing rules
- **Outreach Suggestions**: Drafts LinkedIn networking messages for each application

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- [Ollama](https://ollama.com/download)
- NVIDIA GPU with 8+ GB VRAM

### Setup

```bash
# 1. Install the model (set OLLAMA_MODELS=D:\ollama_models for D: drive storage)
ollama pull qwen3:8b

# 2. Backend
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env

# 3. Frontend
cd ../frontend
npm install

# 4. Run
# Terminal 1:
cd backend && python -m uvicorn api.main:app --reload --port 8000

# Terminal 2:
cd frontend && npm run dev
```

Open http://localhost:5173

## Documentation

- [Human Instructions](docs/HUMAN_INSTRUCTIONS.md) — Full setup and usage guide
- [Claude Code Instructions](docs/CLAUDE_CODE_INSTRUCTIONS.md) — Development guide for AI coding agents

## Architecture

```
React Frontend ←→ FastAPI Backend ←→ Ollama (Qwen3-8B)
                                  ←→ DuckDuckGo (web search)
                                  ←→ TinyDB (JSON database)
                                  ←→ ReportLab (PDF generation)
```

## License

MIT
