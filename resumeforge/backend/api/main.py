"""ResumeForge — FastAPI application entry point."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

load_dotenv()

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
EXPORTS_DIR = Path(os.getenv("EXPORTS_DIR", "./data/exports"))

for d in [DATA_DIR, EXPORTS_DIR, DATA_DIR / "linkedin_export"]:
    d.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    from services.queue_manager import queue_manager  # noqa: F811

    yield
    # Cleanup: nothing persistent beyond files


app = FastAPI(
    title="ResumeTailor",
    version="0.1.0",
    description="Local AI-powered resume & cover letter pipeline",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ──────────────────────────────────────────────
from api.routes_generate import router as generate_router  # noqa: E402
from api.routes_experience import router as experience_router  # noqa: E402
from api.routes_templates import router as templates_router  # noqa: E402
from api.routes_settings import router as settings_router  # noqa: E402
from api.routes_scan import router as scan_router  # noqa: E402

app.include_router(generate_router, prefix="/api")
app.include_router(experience_router, prefix="/api/experience")
app.include_router(templates_router, prefix="/api/templates")
app.include_router(settings_router, prefix="/api/settings")
app.include_router(scan_router, prefix="/api/scan")

# Serve exported PDFs
if EXPORTS_DIR.exists():
    app.mount("/exports", StaticFiles(directory=str(EXPORTS_DIR)), name="exports")


@app.get("/api/health")
async def health_check():
    """Check backend + Ollama connectivity."""
    import httpx

    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_ok = False
    model_loaded = False
    model_name = os.getenv("OLLAMA_MODEL", "qwen3:8b")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{ollama_url}/api/tags")
            if resp.status_code == 200:
                ollama_ok = True
                models = resp.json().get("models", [])
                model_loaded = any(model_name in m.get("name", "") for m in models)
    except Exception:
        pass

    return {
        "status": "ok",
        "ollama_connected": ollama_ok,
        "model_loaded": model_loaded,
        "model_name": model_name,
    }
