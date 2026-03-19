"""
Presentation API Routes
POST /api/presentation/generate  — generate and download .pptx file.

Supports both:
  - structured files (CSV / Excel) — data-focused 10 slides
  - unstructured files (PDF / DOCX / TXT) — document-focused 10 slides
"""

import logging
import urllib.parse
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional

from app.agents.orchestrator import orchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/presentation", tags=["Presentation"])


class PresentationRequest(BaseModel):
    session_id:        str
    include_storyline: bool = True


@router.post("/generate")
async def generate_presentation(request: PresentationRequest):
    """
    Generate a 10-slide .pptx business presentation.

    Works for both structured (CSV/Excel) and unstructured (PDF/DOCX/TXT) files.
    Returns the .pptx as a downloadable binary response.
    """
    session = orchestrator.get_session(request.session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail="No active session found. Upload and analyze a file first.",
        )

    file_type = session.get("file_type")
    filename  = session.get("filename", "report")

    try:
        if file_type == "structured":
            pptx_bytes = _generate_structured_ppt(request, session, filename)

        elif file_type == "unstructured":
            pptx_bytes = _generate_document_ppt(request, session, filename)

        else:
            raise HTTPException(status_code=400, detail=f"Unknown file type: {file_type}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"PPT generation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"PPT generation failed: {str(e)}")

    safe_name = urllib.parse.quote(f"{filename.rsplit('.', 1)[0]}_report.pptx")
    return Response(
        content=pptx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


# ── Private helpers ───────────────────────────────────────────────────────────

def _generate_structured_ppt(request, session, filename: str) -> bytes:
    """Build data-analytics PPT for CSV / Excel files."""
    from app.agents.presentation_agent import generate_ppt
    from app.agents.storytelling_agent import generate_storyline

    analysis = session.get("analysis")
    if not analysis:
        raise HTTPException(
            status_code=400,
            detail="No analysis data found. Re-upload your file.",
        )

    storyline = None
    if request.include_storyline:
        try:
            storyline = generate_storyline(
                analysis=analysis,
                session_id=request.session_id,
            )
        except Exception as e:
            logger.warning(f"Storyline skipped (non-fatal): {e}")

    return generate_ppt(analysis=analysis, storyline=storyline, filename=filename)


def _generate_document_ppt(request, session, filename: str) -> bytes:
    """Build document-intelligence PPT for PDF / DOCX / TXT files."""
    from app.agents.presentation_agent import generate_document_ppt
    from app.utils.document_insight_extractor import extract_document_insights

    doc_data = extract_document_insights(
        session_id=request.session_id,
        filename=filename,
        retrieval_agent=orchestrator.retrieval_agent,
        document_chunks=session.get("document_chunks", 0),
        text_char_count=session.get("text_char_count", 0),
    )
    return generate_document_ppt(doc_data=doc_data, filename=filename)
