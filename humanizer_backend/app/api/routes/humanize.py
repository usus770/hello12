"""
Humanize API routes — the main endpoints.
POST /api/v1/humanize — run the full pipeline
GET /api/v1/jobs/{job_id} — poll job status
"""

import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.db.job import HumanizeJob
from app.models.schemas.humanize import (
    HumanizeRequest, HumanizeResponse, JobStatusResponse,
    ChangesSummary, WordCount,
)
from app.api.deps import get_current_user
from app.models.db.user import User
from app.config import settings
from app.pipeline.state import PipelineState
import structlog

log = structlog.get_logger()
router = APIRouter(prefix="/api/v1", tags=["humanize"])


async def _run_pipeline(text: str, tone: str, target_score: float) -> PipelineState:
    """Execute the full LangGraph pipeline."""
    from app.pipeline.graph import pipeline

    initial_state: PipelineState = {
        "original_text": text,
        "chunks": [],
        "stripped_chunks": [],
        "perplexity_scores": {},
        "burstiness_scores": {},
        "rewritten_chunks": [],
        "style_applied_chunks": [],
        "noise_applied_chunks": [],
        "final_text": "",
        "semantic_similarity": 0.0,
        "detector_score_before": 0.0,
        "detector_score_after": 0.0,
        "flagged_chunk_ids": [],
        "iteration": 0,
        "max_iterations": settings.DETECTOR_FEEDBACK_ITERATIONS,
        "changes_log": [],
        "tone": tone,
        "target_score": target_score,
        "error": None,
        "llm_provider_used": "none",
        "warnings": [],
    }

    # Run the pipeline (LangGraph handles the graph traversal)
    result = await pipeline.ainvoke(initial_state)
    return result


async def _run_pipeline_background(job_id: str, text: str, tone: str, target_score: float):
    """Background task: run pipeline and update job in DB."""
    from app.database import async_session

    async with async_session() as db:
        try:
            # Update status to processing
            result = await db.execute(select(HumanizeJob).where(HumanizeJob.id == job_id))
            job = result.scalar_one()
            job.status = "processing"
            await db.commit()

            # Run pipeline
            start_time = time.time()
            state = await _run_pipeline(text, tone, target_score)
            elapsed_ms = int((time.time() - start_time) * 1000)

            # Update job with results
            job.status = "done"
            job.result_text = state.get("final_text", "")
            job.ai_score_before = state.get("detector_score_before")
            job.ai_score_after = state.get("detector_score_after")
            job.semantic_similarity = state.get("semantic_similarity")
            job.iterations_run = state.get("iteration", 0)
            job.changes_log = state.get("changes_log")
            job.detector_breakdown = state.get("detector_breakdown")
            job.warnings = state.get("warnings")
            job.word_count_out = len(state.get("final_text", "").split())
            job.processing_ms = elapsed_ms
            job.completed_at = datetime.now(timezone.utc)
            await db.commit()

            log.info("background_job_complete", job_id=job_id, elapsed_ms=elapsed_ms)

        except Exception as e:
            log.error("background_job_failed", job_id=job_id, error=str(e))
            result = await db.execute(select(HumanizeJob).where(HumanizeJob.id == job_id))
            job = result.scalar_one()
            job.status = "failed"
            job.error_message = str(e)
            await db.commit()


@router.post("/humanize", response_model=HumanizeResponse)
async def humanize(
    req: HumanizeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_current_user),
):
    """
    Humanize AI-generated text using the multi-stage pipeline.
    Short texts (<1500 chars): processed synchronously.
    Long texts: queued as background job, returns job_id for polling.
    """
    text = req.text.strip()
    if len(text) > settings.MAX_INPUT_CHARS:
        raise HTTPException(status_code=400, detail=f"Text exceeds {settings.MAX_INPUT_CHARS} character limit")

    user_id = user.id if user else None
    job_id = str(uuid.uuid4())
    word_count_in = len(text.split())

    # Create job record
    job = HumanizeJob(
        id=job_id,
        user_id=user_id,
        original_text=text,
        tone=req.tone,
        word_count_in=word_count_in,
    )
    db.add(job)
    await db.commit()

    # Sync vs async decision
    if len(text) <= settings.SYNC_THRESHOLD_CHARS:
        # SYNC: run pipeline directly
        start_time = time.time()

        try:
            state = await _run_pipeline(text, req.tone, req.target_detector_score)
            elapsed_ms = int((time.time() - start_time) * 1000)

            # Update job
            result = await db.execute(select(HumanizeJob).where(HumanizeJob.id == job_id))
            job = result.scalar_one()
            job.status = "done"
            job.result_text = state.get("final_text", "")
            job.ai_score_before = state.get("detector_score_before")
            job.ai_score_after = state.get("detector_score_after")
            job.semantic_similarity = state.get("semantic_similarity")
            job.iterations_run = state.get("iteration", 0)
            job.changes_log = state.get("changes_log")
            job.detector_breakdown = state.get("detector_breakdown")
            job.warnings = state.get("warnings")
            job.word_count_out = len(state.get("final_text", "").split())
            job.processing_ms = elapsed_ms
            job.completed_at = datetime.now(timezone.utc)
            await db.commit()

            changes_log = state.get("changes_log", [])
            rules_count = len([c for c in changes_log if not c["rule_name"].startswith("llm_")])
            llm_count = len([c for c in changes_log if c["rule_name"].startswith("llm_")])

            return HumanizeResponse(
                job_id=job_id,
                status="done",
                original_text=text,
                result_text=state.get("final_text", ""),
                ai_score_before=state.get("detector_score_before"),
                ai_score_after=state.get("detector_score_after"),
                semantic_similarity=state.get("semantic_similarity"),
                iterations_run=state.get("iteration", 0),
                word_count=WordCount(input=word_count_in, output=len(state.get("final_text", "").split())),
                changes_summary=ChangesSummary(
                    rules_applied=rules_count,
                    llm_rewrites=llm_count,
                    llm_provider=state.get("llm_provider_used", "none"),
                ),
                detector_breakdown=state.get("detector_breakdown"),
                warnings=state.get("warnings", []),
                processing_ms=elapsed_ms,
            )

        except Exception as e:
            log.error("sync_pipeline_failed", error=str(e))
            raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")
    else:
        # ASYNC: queue background task
        background_tasks.add_task(
            _run_pipeline_background, job_id, text, req.tone, req.target_detector_score
        )

        return HumanizeResponse(
            job_id=job_id,
            status="queued",
            poll_url=f"/api/v1/jobs/{job_id}",
        )


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    """Poll job status for async humanization requests."""
    result = await db.execute(select(HumanizeJob).where(HumanizeJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        result_text=job.result_text,
        ai_score_after=job.ai_score_after,
        processing_ms=job.processing_ms,
        error_message=job.error_message,
    )
