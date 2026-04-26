"""
FastAPI Application Entry Point
Configures CORS, mounts routers, and handles startup/shutdown lifecycle.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os

from app.config import settings
from app.utils.debug_log import log_event
from app.routes.upload_routes import router as upload_router
from app.routes.query_routes import router as query_router
from app.routes.storyline_routes import router as storyline_router
from app.routes.presentation_routes import router as presentation_router
from app.routes.db_routes import router as db_router
from app.models.mongo_models import init_indexes, close_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("backend_app.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle management."""
    # Startup
    logger.info("Starting Autonomous Analytics Platform...")
    try:
        await init_indexes()
        logger.info("MongoDB indexes initialized")
    except Exception as e:
        logger.warning(f"MongoDB not available (will use in-memory fallback): {e}")

    # Ensure upload directory exists
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.chromadb_path, exist_ok=True)

    logger.info(f"Upload dir: {settings.upload_dir}")
    logger.info(f"ChromaDB path: {settings.chromadb_path}")
    logger.info(f"LLM provider: {settings.llm_provider}")
    logger.info("Platform ready")

    yield

    # Shutdown
    logger.info("Shutting down...")
    await close_database()
    logger.info("Goodbye!")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Autonomous Business Analytics AI Platform",
        description=(
            "A multi-agent AI platform for automated business data analysis, "
            "RAG document retrieval, and intelligent recommendations."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            settings.frontend_url,
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount routers
    app.include_router(upload_router)
    app.include_router(query_router)
    app.include_router(storyline_router)
    app.include_router(presentation_router)
    app.include_router(db_router)

    # Health check
    @app.get("/health", tags=["System"])
    async def health_check():
        # #region agent log
        log_event(
            hypothesisId="H9",
            runId="post-fix",
            location="backend/app/main.py:health_check",
            message="Health check hit",
            data={"pid": os.getpid(), "llm_provider": settings.llm_provider},
        )
        # #endregion
        return JSONResponse(content={
            "status": "healthy",
            "platform": "Autonomous Business Analytics AI Platform",
            "version": "1.0.0",
            "llm_provider": settings.llm_provider,
        })

    @app.get("/", tags=["System"])
    async def root():
        return JSONResponse(content={
            "message": "Autonomous Business Analytics AI Platform",
            "docs": "/docs",
            "health": "/health",
        })

    return app


app = create_app()
