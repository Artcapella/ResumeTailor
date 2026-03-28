"""Async generation queue — processes jobs one at a time with status tracking."""
from __future__ import annotations

import asyncio
import traceback
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Coroutine, Optional


class JobStatus(str, Enum):
    QUEUED = "queued"
    ANALYZING = "analyzing"
    RESEARCHING = "researching"
    MATCHING = "matching"
    GENERATING = "generating"
    HUMANIZING = "humanizing"
    RENDERING = "rendering"
    SANITIZING = "sanitizing"
    SCANNING = "scanning"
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
    opt_out_ai_screening: bool = False
    status: JobStatus = JobStatus.QUEUED
    progress_message: str = ""
    progress_pct: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None
    result: Optional[dict] = None
    error: Optional[str] = None
    thinking_log: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "job_text": self.job_text[:200] + "..." if len(self.job_text) > 200 else self.job_text,
            "user_notes": self.user_notes[:100],
            "generate_resume": self.generate_resume,
            "generate_cover_letter": self.generate_cover_letter,
            "status": self.status.value,
            "progress_message": self.progress_message,
            "progress_pct": self.progress_pct,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "error": self.error,
            "has_result": self.result is not None,
        }


class QueueManager:
    """Single-worker async queue for generation jobs."""

    def __init__(self):
        self.queue: list[QueueItem] = []
        self.current: Optional[QueueItem] = None
        self.history: list[QueueItem] = []  # Completed/failed items
        self._processing = False
        self._lock = asyncio.Lock()
        self._subscribers: dict[str, asyncio.Queue] = {}  # SSE subscribers per job ID

    async def add(self, item: QueueItem) -> str:
        """Add a job to the queue. Returns the job ID."""
        self.queue.append(item)
        if not self._processing:
            asyncio.create_task(self._process_loop())
        return item.id

    async def cancel(self, job_id: str) -> bool:
        """Remove a queued (not yet started) job."""
        for i, item in enumerate(self.queue):
            if item.id == job_id:
                self.queue.pop(i)
                return True
        return False

    def get_item(self, job_id: str) -> Optional[QueueItem]:
        """Look up a job by ID across queue, current, and history."""
        if self.current and self.current.id == job_id:
            return self.current
        for item in self.queue:
            if item.id == job_id:
                return item
        for item in self.history:
            if item.id == job_id:
                return item
        return None

    def get_status(self) -> dict:
        return {
            "current": self.current.to_dict() if self.current else None,
            "queue": [item.to_dict() for item in self.queue],
            "history": [item.to_dict() for item in self.history[-20:]],  # Last 20
            "queue_length": len(self.queue),
            "is_processing": self._processing,
        }

    # ── SSE subscription ───────────────────────────────────────────
    def subscribe(self, job_id: str) -> asyncio.Queue:
        """Subscribe to progress updates for a job. Returns an asyncio.Queue."""
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(job_id, q)
        return q

    def unsubscribe(self, job_id: str):
        self._subscribers.pop(job_id, None)

    async def _notify(self, job_id: str, data: dict):
        """Push an update to subscribers."""
        q = self._subscribers.get(job_id)
        if q:
            await q.put(data)

    # ── Processing loop ────────────────────────────────────────────
    async def _process_loop(self):
        async with self._lock:
            if self._processing:
                return
            self._processing = True

        try:
            while self.queue:
                self.current = self.queue.pop(0)
                await self._run_job(self.current)
                self.history.append(self.current)
                self.current = None
        finally:
            self._processing = False

    async def _run_job(self, item: QueueItem):
        """Execute the full generation pipeline for one queue item."""
        try:
            from services.resume_generator import run_generation_pipeline

            async def progress_cb(status: JobStatus, message: str, pct: int = 0):
                item.status = status
                item.progress_message = message
                item.progress_pct = pct
                await self._notify(item.id, {
                    "status": status.value,
                    "message": message,
                    "pct": pct,
                })

            result = await run_generation_pipeline(
                job_text=item.job_text,
                user_notes=item.user_notes,
                generate_resume=item.generate_resume,
                generate_cover_letter=item.generate_cover_letter,
                template_id=item.template_id,
                opt_out=item.opt_out_ai_screening,
                progress_callback=progress_cb,
            )

            item.status = JobStatus.COMPLETE
            item.completed_at = datetime.now().isoformat()
            item.result = result
            item.thinking_log = result.get("thinking_log", "")
            await self._notify(item.id, {"status": "complete", "result": result})

        except Exception as e:
            item.status = JobStatus.FAILED
            item.error = f"{type(e).__name__}: {e}"
            item.completed_at = datetime.now().isoformat()
            await self._notify(item.id, {
                "status": "failed",
                "error": item.error,
                "traceback": traceback.format_exc(),
            })


# ── Module-level singleton ─────────────────────────────────────────
queue_manager = QueueManager()
