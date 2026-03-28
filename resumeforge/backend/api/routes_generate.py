"""API routes for resume/cover letter generation and queue management."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from models.generation import GenerateRequest
from services.queue_manager import QueueItem, queue_manager

router = APIRouter()


@router.post("/generate")
async def start_generation(req: GenerateRequest):
    """Add a generation job to the queue. Returns the job ID immediately."""
    item = QueueItem(
        job_text=req.job_text,
        user_notes=req.user_notes,
        generate_resume=req.generate_resume,
        generate_cover_letter=req.generate_cover_letter,
        template_id=req.template_id,
        opt_out_ai_screening=req.opt_out_ai_screening,
    )
    job_id = await queue_manager.add(item)
    return {"job_id": job_id, "status": "queued"}


@router.get("/queue")
async def get_queue_status():
    """Return current queue state: active job, waiting jobs, recent history."""
    return queue_manager.get_status()


@router.get("/queue/{job_id}")
async def get_job_status(job_id: str):
    """Get status of a specific job."""
    item = queue_manager.get_item(job_id)
    if not item:
        raise HTTPException(404, "Job not found")
    return item.to_dict()


@router.get("/queue/{job_id}/result")
async def get_job_result(job_id: str):
    """Get the full result of a completed job."""
    item = queue_manager.get_item(job_id)
    if not item:
        raise HTTPException(404, "Job not found")
    if item.status.value != "complete":
        raise HTTPException(400, f"Job is not complete (status: {item.status.value})")
    return {
        "result": item.result,
        "thinking_log": item.thinking_log,
    }


@router.delete("/queue/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a queued (not yet started) job."""
    removed = await queue_manager.cancel(job_id)
    if not removed:
        raise HTTPException(404, "Job not found in queue (may already be processing)")
    return {"status": "cancelled"}


@router.get("/queue/{job_id}/stream")
async def stream_job_progress(job_id: str):
    """SSE endpoint for real-time generation progress updates."""

    async def event_generator():
        q = queue_manager.subscribe(job_id)
        try:
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=120.0)
                    yield f"data: {json.dumps(data)}\n\n"
                    if data.get("status") in ("complete", "failed"):
                        break
                except asyncio.TimeoutError:
                    yield f"data: {json.dumps({'status': 'heartbeat'})}\n\n"
        finally:
            queue_manager.unsubscribe(job_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
