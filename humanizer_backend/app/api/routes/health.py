"""Health check + history endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.db.job import HumanizeJob
from app.models.db.user import User
from app.api.deps import get_current_user, require_auth
from app.config import settings

router = APIRouter(prefix="/api/v1", tags=["system"])


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    """System health check."""
    db_ok = True
    try:
        await db.execute(select(func.count()).select_from(HumanizeJob))
    except Exception:
        db_ok = False

    # Check Ollama
    ollama_ok = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            ollama_ok = resp.status_code == 200
    except Exception:
        pass

    return {
        "status": "ok" if db_ok else "degraded",
        "db": db_ok,
        "ollama": ollama_ok,
        "ollama_model": settings.OLLAMA_MODEL,
        "environment": settings.ENVIRONMENT,
        "llm_providers": {
            "groq": bool(settings.GROQ_API_KEY),
            "ollama": ollama_ok,
            "openai": bool(settings.OPENAI_API_KEY),
            "anthropic": bool(settings.ANTHROPIC_API_KEY),
        },
        "detectors": {
            "local_perplexity": True,
            "gptzero": bool(settings.GPTZERO_API_KEY),
            "sapling": bool(settings.SAPLING_API_KEY),
        },
    }


@router.get("/history")
async def history(
    user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    limit: int = 20,
    offset: int = 0,
):
    """Get paginated job history for authenticated user."""
    result = await db.execute(
        select(HumanizeJob)
        .where(HumanizeJob.user_id == user.id)
        .order_by(HumanizeJob.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    jobs = result.scalars().all()

    return {
        "total": len(jobs),
        "items": [
            {
                "job_id": j.id,
                "status": j.status,
                "tone": j.tone,
                "word_count_in": j.word_count_in,
                "ai_score_before": j.ai_score_before,
                "ai_score_after": j.ai_score_after,
                "processing_ms": j.processing_ms,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in jobs
        ],
    }
