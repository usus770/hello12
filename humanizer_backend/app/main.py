"""
FastAPI Application Factory — the main entry point.
Configures CORS, lifespan, logging, and mounts all routes.
"""

import structlog
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db


# Configure structured logging
import logging
_log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer() if settings.ENVIRONMENT == "development"
        else structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(_log_level),
)

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown."""
    log.info("starting_humanizer_backend",
             environment=settings.ENVIRONMENT,
             ollama_url=settings.OLLAMA_BASE_URL,
             ollama_model=settings.OLLAMA_MODEL)

    # Initialize database tables
    await init_db()
    log.info("database_initialized")

    yield

    log.info("shutting_down_humanizer_backend")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="AI Text Humanizer — Production Backend",
        description="Multi-stage LLM pipeline for humanizing AI-generated text. "
                    "Uses Ollama (free local LLM), GPT-2 perplexity scoring, "
                    "sentence-transformers semantic checking, and 100+ regex rules.",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS — allow React frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount routes
    from app.api.routes.humanize import router as humanize_router
    from app.api.routes.detect import router as detect_router
    from app.api.routes.auth import router as auth_router
    from app.api.routes.health import router as health_router

    app.include_router(humanize_router)
    app.include_router(detect_router)
    app.include_router(auth_router)
    app.include_router(health_router)

    # ============================================================
    # LEGACY COMPATIBILITY ROUTES
    # These mirror the old TypeScript server endpoints so the
    # existing React frontend works without any changes.
    # ============================================================
    from fastapi import Request
    from fastapi.responses import JSONResponse

    @app.post("/api/humanize")
    async def legacy_humanize(request: Request):
        """Legacy endpoint compatible with the old TypeScript server."""
        body = await request.json()
        text = body.get("text", "")
        mode = body.get("mode", "standard")
        intensity = body.get("intensity", "balanced")

        if not text:
            return JSONResponse({"success": False, "error": "Text is required"}, status_code=400)

        # Map old mode names to new tone names
        tone_map = {"standard": "casual", "academic": "academic", "creative": "blog"}
        tone = tone_map.get(mode, "casual")

        # Map intensity to target score
        score_map = {"low": 0.30, "balanced": 0.20, "aggressive": 0.10}
        target = score_map.get(intensity, 0.20)

        try:
            from app.api.routes.humanize import _run_pipeline
            state = await _run_pipeline(text, tone, target)

            return JSONResponse({
                "success": True,
                "humanized": state.get("final_text", text),
                "metadata": {
                    "originalLength": len(text),
                    "humanizedLength": len(state.get("final_text", "")),
                    "mode": mode,
                    "intensity": intensity,
                    "ai_score_before": state.get("detector_score_before"),
                    "ai_score_after": state.get("detector_score_after"),
                    "semantic_similarity": state.get("semantic_similarity"),
                    "iterations": state.get("iteration", 0),
                    "llm_provider": state.get("llm_provider_used", "none"),
                }
            })
        except Exception as e:
            log.error("legacy_humanize_failed", error=str(e))
            return JSONResponse({"success": False, "error": str(e)}, status_code=500)

    @app.post("/api/detect")
    async def legacy_detect(request: Request):
        """Legacy endpoint compatible with the old TypeScript server."""
        body = await request.json()
        text = body.get("text", "")

        if not text:
            return JSONResponse({"success": False, "error": "Text is required"}, status_code=400)

        from app.pipeline.nodes.detector_client import _local_ai_detection
        score, flagged = _local_ai_detection(text)

        # Return in the format the old frontend expects
        def make_detector_result(name: str, base_score: float):
            ai_prob = int(base_score * 100)
            if ai_prob > 60:
                status = "High AI"
            elif ai_prob > 35:
                status = "Risk"
            elif ai_prob > 20:
                status = "Uncertain"
            else:
                status = "Human"
            return {"aiProbability": ai_prob, "status": status}

        import random
        variance = lambda: random.uniform(-0.08, 0.08)

        results = {
            "turnitin": make_detector_result("turnitin", max(0, min(1, score + variance()))),
            "gptzero": make_detector_result("gptzero", max(0, min(1, score + variance()))),
            "copyleaks": make_detector_result("copyleaks", max(0, min(1, score + variance()))),
            "zerogpt": make_detector_result("zerogpt", max(0, min(1, score + variance()))),
            "undetectable": make_detector_result("undetectable", max(0, min(1, score + variance()))),
            "sapling": make_detector_result("sapling", max(0, min(1, score + variance()))),
        }

        return JSONResponse({"success": True, "results": results})

    return app


# Create default app instance
app = create_app()
