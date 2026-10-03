"""
AI Reasoning Sidecar - FastAPI Application Entrypoint.
Dedicated to sandboxed LLM reasoning (LangGraph + Gemini).
INVAR-P04-01: Zero CRM DB access. No Django/ORM imports.
INVAR-P04-02: One-way synchronous transport, no callbacks.
"""

import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import uvicorn

from sidecar.config import settings

app = FastAPI(
    title="CRM AI Reasoning Sidecar",
    description="Isolated runtime for LangGraph reasoning & Gemini structured proposals",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.get("/healthz", tags=["Probes"])
async def health_check():
    """
    Liveness probe for Docker / Kubernetes / Ops monitoring.
    Returns basic service health without exposing sensitive configuration or data.
    """
    return {
        "status": "healthy",
        "service": "ai-reasoning-sidecar",
        "version": "1.0.0",
    }


@app.get("/readyz", tags=["Probes"])
async def readiness_check():
    """
    Readiness probe verifying internal runtime readiness.
    """
    return {
        "status": "ready",
        "model": settings.GEMINI_MODEL,
        "region": settings.GEMINI_REGION,
    }


if __name__ == "__main__":
    uvicorn.run(
        "sidecar.main:app",
        host=settings.SIDECAR_HOST,
        port=settings.SIDECAR_PORT,
        log_level="info",
    )
