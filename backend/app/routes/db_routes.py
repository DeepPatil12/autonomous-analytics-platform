"""
Database Setup & Testing Routes
Provides CRUD endpoints to verify User, Workspace, Analysis, and RAG Chat storage.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from app.models.mongo_models import (
    User, Workspace, Analysis, ChatMessage, RAGChatSession,
    create_user, get_user_by_email,
    create_workspace, get_workspaces_for_user,
    store_analysis, get_analyses_for_workspace,
    store_chat_message, get_chat_session
)
import passlib.hash

router = APIRouter(prefix="/api/db", tags=["Database Test & Verification"])


@router.post("/users", response_model=Dict[str, Any])
async def add_user(user_data: dict):
    """Create a new user."""
    # Hash password in a real app, mock it here:
    if "password" in user_data:
        pwd = passlib.hash.bcrypt.hash(user_data["password"])
    else:
        pwd = "hashed_password"
        
    try:
        user = User(
            name=user_data.get("name", "Test User"),
            email=user_data.get("email", "test@example.com"),
            password_hash=pwd
        )
        user_id = await create_user(user)
        return {"success": True, "user_id": user_id, "email": user.email}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/users/{email}")
async def get_user(email: str):
    """Retrieve user by email."""
    user = await get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user["_id"], "name": user["name"], "email": user["email"]}


@router.post("/workspaces", response_model=Dict[str, Any])
async def add_workspace(workspace_data: dict):
    """Create a workspace for a specific user."""
    try:
        ws = Workspace(
            user_id=workspace_data["user_id"],
            name=workspace_data.get("name", "Default Workspace"),
            description=workspace_data.get("description", "")
        )
        ws_id = await create_workspace(ws)
        return {"success": True, "workspace_id": ws_id}
    except KeyError:
        raise HTTPException(status_code=400, detail="Missing user_id")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/workspaces/user/{user_id}")
async def list_workspaces(user_id: str):
    """List workspaces for a user."""
    return await get_workspaces_for_user(user_id)


@router.post("/analyses", response_model=Dict[str, Any])
async def add_analysis(analysis_data: dict):
    """Store an analysis under a workspace."""
    try:
        analysis = Analysis(
            workspace_id=analysis_data["workspace_id"],
            analysis_type=analysis_data.get("analysis_type", "test_analysis"),
            uploaded_file=analysis_data.get("uploaded_file", {"name": "test.txt", "size": 120}),
            results=analysis_data.get("results", {"status": "success"})
        )
        a_id = await store_analysis(analysis)
        return {"success": True, "analysis_id": a_id}
    except KeyError:
        raise HTTPException(status_code=400, detail="Missing workspace_id")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analyses/workspace/{workspace_id}")
async def list_analyses(workspace_id: str):
    """List analyses for a workspace."""
    return await get_analyses_for_workspace(workspace_id)


@router.post("/chats", response_model=Dict[str, Any])
async def add_chat(chat_data: dict):
    """Store a chat message in a chat session under a workspace."""
    try:
        msg = ChatMessage(
            role=chat_data.get("role", "user"),
            content=chat_data.get("content", "Hello database")
        )
        # Using workspace_id as required, and optionally a session_id
        session_id = await store_chat_message(
            workspace_id=chat_data["workspace_id"],
            message=msg,
            session_id=chat_data.get("session_id", "default_test_session")
        )
        return {"success": True, "session_id": session_id}
    except KeyError:
        raise HTTPException(status_code=400, detail="Missing workspace_id")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/chats/workspace/{workspace_id}/session/{session_id}")
async def get_chat(workspace_id: str, session_id: str):
    """Get the full log of a RAG chat session."""
    session = await get_chat_session(workspace_id, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session
