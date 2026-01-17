"""
FastAPI Main Application Entry Point
Medical RAG Chatbot Backend
"""

import sys
import os
from pathlib import Path

# Add parent directory to Python path for data_ingestion imports
backend_dir = Path(__file__).parent.parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import logging
from app.core.config import settings
from app.core.logging_config import setup_logging
from app.middleware.rate_limit import RateLimitMiddleware

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Event handlers
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"Starting Medical RAG Chatbot in {settings.ENVIRONMENT} mode")
    logger.info(f"Debug mode: {settings.DEBUG}")
    yield
    # Shutdown
    logger.info("Shutting down Medical RAG Chatbot")


# Initialize FastAPI app
app = FastAPI(
    title="Medical RAG Chatbot API",
    description="Production-grade RAG system for medical document Q&A",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted Host Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)

# Rate Limiting Middleware
if settings.RATE_LIMIT_ENABLED:
    app.add_middleware(
        RateLimitMiddleware,
        requests_per_minute=settings.RATE_LIMIT_PER_MINUTE,
        requests_per_hour=settings.RATE_LIMIT_PER_HOUR,
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Medical RAG Chatbot API",
        "docs": "/api/docs",
        "health": "/health",
    }


# Import and include routers
from app.api import chat, ingest, auth

# Authentication endpoints (Phase 5 - Backend API)
app.include_router(auth.router, tags=["authentication"])

# Chat endpoints (Phase 4 - RAG Engine)
app.include_router(chat.router, tags=["chat"])

# Document ingestion endpoints (Phase 3)
app.include_router(ingest.router, tags=["documents"])

# Additional routers to be added in future phases:
# from app.api import auth, admin
# app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
# app.include_router(admin.router, prefix="/api/admin", tags=["admin"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
