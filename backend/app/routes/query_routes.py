"""
Query API Routes
Handles natural language queries, chat history, and follow-up analysis.
"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.agents.orchestrator import orchestrator
from app.models.mongo_models import (
    ChatMessage, save_chat_message, get_chat_history
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Query"])


class QueryRequest(BaseModel):
    query: str
    session_id: str
    include_charts: bool = True


class QueryResponse(BaseModel):
    success: bool
    session_id: str
    query: str
    answer: str
    charts: list = []
    sources: list = []
    query_type: str = "unknown"


@router.post("/query")
async def process_query(request: QueryRequest):
    """
    Process a natural language query about the uploaded file.
    
    Supports:
    - Statistical questions about tabular data
    - Trend and comparison queries
    - Document content questions (RAG)
    - Business insight requests
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    if not request.session_id:
        raise HTTPException(status_code=400, detail="session_id is required")

    logger.info(f"Query received: '{request.query[:80]}' for session {request.session_id}")

    # Save user message to history
    try:
        await save_chat_message(ChatMessage(
            session_id=request.session_id,
            role="user",
            content=request.query,
        ))
    except Exception as e:
        logger.warning(f"Chat save error (non-fatal): {e}")

    # Get chat history for context
    try:
        history = await get_chat_history(request.session_id, limit=10)
    except Exception:
        history = []

    # Process through orchestrator
    try:
        result = orchestrator.process_query(
            query=request.query,
            session_id=request.session_id,
            chat_history=history,
        )
    except Exception as e:
        logger.error(f"Query processing error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")

    answer = result.get("answer", "Unable to process query.")
    charts = result.get("charts", []) if request.include_charts else []
    sources = result.get("sources", [])

    # Save assistant response
    try:
        await save_chat_message(ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=answer,
            metadata={"query_type": result.get("query_type"), "chart_count": len(charts)},
        ))
    except Exception as e:
        logger.warning(f"Assistant message save error (non-fatal): {e}")

    return JSONResponse(content={
        "success": True,
        "session_id": request.session_id,
        "query": request.query,
        "answer": answer,
        "charts": charts,
        "sources": sources,
        "query_type": result.get("query_type", "unknown"),
        "filename": result.get("filename"),
    })


@router.get("/history")
async def get_history(session_id: str, limit: int = 50):
    """
    Retrieve chat history for a session.
    
    Returns messages in chronological order.
    """
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id is required")

    try:
        messages = await get_chat_history(session_id, limit=limit)
    except Exception as e:
        logger.error(f"History retrieval error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve chat history")

    # Convert datetime objects to strings for JSON serialization
    serialized = []
    for msg in messages:
        msg_copy = dict(msg)
        if "timestamp" in msg_copy:
            msg_copy["timestamp"] = str(msg_copy["timestamp"])
        serialized.append(msg_copy)

    return JSONResponse(content={
        "success": True,
        "session_id": session_id,
        "message_count": len(serialized),
        "messages": serialized,
    })


@router.get("/session/{session_id}/status")
async def get_session_status(session_id: str):
    """Get current session status and file info."""
    session = orchestrator.get_session(session_id)
    if not session:
        return JSONResponse(content={
            "active": False,
            "session_id": session_id,
            "message": "No active session. Upload a file to begin."
        })

    return JSONResponse(content={
        "active": True,
        "session_id": session_id,
        "file_type": session.get("file_type"),
        "filename": session.get("filename"),
        "analysis_id": session.get("analysis_id"),
    })


@router.post("/session/{session_id}/reset")
async def reset_session(session_id: str):
    """Reset a session, clearing all context."""
    orchestrator.clear_session(session_id)
    return JSONResponse(content={
        "success": True,
        "message": f"Session {session_id} has been reset."
    })
