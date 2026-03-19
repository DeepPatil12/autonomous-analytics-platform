"""
Storyline API Routes
POST /api/storyline/generate  — generate AI narrative from session analysis.

Supports both:
  - structured files (CSV / Excel) — uses insight_extractor + insight_scorer
  - unstructured files (PDF / DOCX / TXT) — uses document_insight_extractor
"""

import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.schemas.storyline_schema import StorylineRequest
from app.agents.orchestrator import orchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/storyline", tags=["Storyline"])


@router.post("/generate")
async def generate_storyline_route(request: StorylineRequest):
    """
    Generate an AI-narrated business storyline from a session's file.

    Works for both structured (CSV/Excel) and unstructured (PDF/DOCX/TXT) files.
    """
    session = orchestrator.get_session(request.session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail="No active session found. Upload and analyze a file first.",
        )

    file_type = session.get("file_type")
    filename  = session.get("filename", "file")

    try:
        if file_type == "structured":
            # ── Structured path ─────────────────────────────────────────
            analysis = session.get("analysis")
            if not analysis:
                raise HTTPException(
                    status_code=400,
                    detail="No analysis data found in session. Re-upload your file.",
                )
            from app.agents.storytelling_agent import generate_storyline
            storyline = generate_storyline(
                analysis=analysis,
                session_id=request.session_id,
                max_nodes=request.max_nodes,
            )

        elif file_type == "unstructured":
            # ── Unstructured path ────────────────────────────────────────
            from app.agents.storytelling_agent import generate_document_storyline
            storyline = generate_document_storyline(
                session_id=request.session_id,
                filename=filename,
                retrieval_agent=orchestrator.retrieval_agent,
                document_chunks=session.get("document_chunks", 0),
                text_char_count=session.get("text_char_count", 0),
                max_nodes=request.max_nodes,
            )

        else:
            raise HTTPException(status_code=400, detail=f"Unknown file type: {file_type}")

        return JSONResponse(content={"success": True, "storyline": storyline})

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Storyline generation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Storyline generation failed: {str(e)}")
