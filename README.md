# ResumeForge

**A full-stack app that tailors resumes and cover letters to a job posting using an LLM that runs on your own machine.**

## The problem

Tailoring an application means decoding the posting, researching the company, choosing relevant experience and checking that the PDF parses correctly. Repeating that for every role is slow, and hosted AI tools require uploading your work history. ResumeForge runs the workflow as one pipeline, with the language model and experience database kept local. Only the company research step searches the web.

## Technical highlights

- **Multi-stage LLM pipeline:** job analysis, company research, reviewer-type detection, experience matching, gap analysis, writing, PDF rendering and parsing checks, with each stage feeding the next.
- **Local inference:** an async client runs Qwen3-8B through Ollama and separates the model's reasoning from its final answer.
- **Structured output handling:** model responses are parsed from JSON, with fallbacks for code fences and surrounding text, then loaded into typed Pydantic models.
- **Skill-gap analysis:** labels each requirement as matched, partial or missing and calculates a coverage score.
- **Async job queue with live progress:** jobs run one at a time to suit a single GPU, while Server-Sent Events stream each stage to the React interface.
- **PDF compatibility scanner:** scores text extraction, headings, contact details, date consistency, file size and page count.
- **LinkedIn import:** converts a LinkedIn data export into structured experience records.

## Architecture

```mermaid
flowchart LR
    UI[React interface] <-->|REST and SSE| API[FastAPI]
    API --> Q[Async job queue] --> P[Generation pipeline]
    P <--> L[Ollama / Qwen3-8B]
    P <--> D[(TinyDB)]
    P <--> W[DuckDuckGo search]
    P --> R[ReportLab PDF] --> S[Compatibility scan]
```

## Tech stack

| Area | Tools |
| --- | --- |
| AI | Qwen3-8B, Ollama |
| Backend | Python, FastAPI, Pydantic, asyncio, HTTPX |
| Frontend | React 18, Vite, Tailwind CSS |
| Data | TinyDB |
| Documents | ReportLab, pypdf, pikepdf |
| Testing | pytest |

## Run it

Requires Python 3.11+, Node.js 18+, [Ollama](https://ollama.com/download) and an NVIDIA GPU with at least 8 GB of VRAM. See the [setup guide](resumeforge/README.md) for full instructions.
