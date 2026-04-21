"""
Upload API Routes
Handles file upload, processing, and result retrieval.
"""

import uuid
import logging
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import os

from app.agents.orchestrator import orchestrator
from app.models.mongo_models import (
    AnalysisResult, FileMetadata,
    save_analysis_result, save_file_metadata, update_file_metadata,
    get_analysis_result, get_session_analysis
)
from app.utils.file_utils import (
    save_upload_file, detect_file_type, get_file_size, format_file_size
)
from app.utils.debug_log import log_event

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Upload"])


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    session_id: Optional[str] = Form(default=None),
):
    """
    Upload and process a business file.
    
    Supports: CSV, XLSX, XLS, PDF, DOCX, TXT
    
    Returns a complete analysis result including:
    - Dataset overview / document summary
    - Statistical analysis (for tabular data)
    - Chart configurations
    - Business recommendations
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # #region agent log
    log_event(
        hypothesisId="H7",
        runId="post-fix",
        location="backend/app/routes/upload_routes.py:upload_file",
        message="Upload request received",
        data={
            "pid": os.getpid(),
            "session_id_present": bool(session_id),
            "filename": file.filename,
        },
    )
    # #endregion

    # Generate session_id if not provided
    if not session_id:
        session_id = str(uuid.uuid4())

    try:
        ext, file_category = detect_file_type(file.filename)
    except ValueError as e:
        raise HTTPException(status_code=415, detail=str(e))

    # Save file to disk
    try:
        file_path, safe_name = await save_upload_file(file, session_id)
    except Exception as e:
        logger.error(f"File save error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    file_size = get_file_size(file_path)
    logger.info(f"Upload received: {file.filename} ({format_file_size(file_size)}) for session {session_id}")

    # Save initial file metadata
    meta = FileMetadata(
        session_id=session_id,
        file_name=file.filename,
        file_type=file_category,
        file_path=file_path,
        file_size=file_size,
    )
    await save_file_metadata(meta)

    # Process the file through the agent pipeline
    try:
        analysis_result = orchestrator.process_upload(
            file_path=file_path,
            filename=file.filename,
            session_id=session_id,
        )
    except Exception as e:
        logger.error(f"Processing error for {file.filename}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"File processing failed: {str(e)}"
        )

    # Persist analysis result to MongoDB
    try:
        db_result = AnalysisResult(
            analysis_id=analysis_result["analysis_id"],
            session_id=session_id,
            file_name=file.filename,
            file_type=file_category,
            summary=analysis_result.get("summary", {}),
            statistics=analysis_result.get("statistics", {}),
            charts=analysis_result.get("charts", []),
            insights=_extract_insights(analysis_result),
            recommendations=_extract_recommendations(analysis_result),
        )
        await save_analysis_result(db_result)
        await update_file_metadata(session_id, {
            "processed": True,
            "analysis_id": analysis_result["analysis_id"]
        })
    except Exception as e:
        logger.warning(f"Persistence error (non-fatal): {e}")

    return JSONResponse(
        content={
            "success": True,
            "session_id": session_id,
            "analysis_id": analysis_result["analysis_id"],
            "file_name": file.filename,
            "file_type": file_category,
            "file_size": format_file_size(file_size),
            "result": analysis_result,
        }
    )


@router.get("/results/{analysis_id}")
async def get_results(analysis_id: str):
    """Retrieve a saved analysis result by ID."""
    result = await get_analysis_result(analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found")
    return JSONResponse(content=result)


@router.get("/session/{session_id}/analysis")
async def get_session_results(session_id: str):
    """Get the latest analysis result for a session."""
    result = await get_session_analysis(session_id)
    if not result:
        raise HTTPException(status_code=404, detail="No analysis found for this session")
    return JSONResponse(content=result)


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """Clear session data, uploaded files, and vector store."""
    orchestrator.clear_session(session_id)
    return JSONResponse(content={"success": True, "message": f"Session {session_id} cleared"})


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _extract_insights(result: dict) -> list:
    recs = result.get("recommendations", {})
    if isinstance(recs, dict):
        return recs.get("key_insights", [])
    return []


def _extract_recommendations(result: dict) -> list:
    recs = result.get("recommendations", {})
    if isinstance(recs, dict):
        # Try new action_plan key first, fall back to old recommendations key
        items = recs.get("action_plan", recs.get("recommendations", []))
        return [
            r.get("action", str(r)) if isinstance(r, dict) else str(r)
            for r in items
        ]
    return []
