"""
MongoDB models and database connection management.
Revised with structured SQL-like relationships: Users -> Workspaces -> Analyses/Chats
"""

import motor.motor_asyncio
from pymongo import ASCENDING, DESCENDING
from datetime import datetime, timezone
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, Field, EmailStr
import logging
from bson import ObjectId

from app.config import settings

logger = logging.getLogger(__name__)

# ─── MongoDB Client ───────────────────────────────────────────────────────────

_client: Optional[motor.motor_asyncio.AsyncIOMotorClient] = None
_db = None


def get_database():
    global _client, _db
    if _client is None:
        try:
            logger.info(f"Connecting to MongoDB at {settings.mongodb_uri}")
            # Ensure the connection is actually tested/awaited usually, but here it's lazy
            _client = motor.motor_asyncio.AsyncIOMotorClient(
                settings.mongodb_uri, 
                serverSelectionTimeoutMS=5000
            )
            _db = _client[settings.mongodb_database]
            logger.info(f"MongoDB connection initialized to DB: {settings.mongodb_database}")
        except Exception as e:
            logger.error(f"Failed to initialize MongoDB connection: {e}", exc_info=True)
            raise e
    return _db


async def init_indexes():
    """Create MongoDB indexes for performance."""
    db = get_database()
    try:
        # Check connection explicitly
        await db.command("ping")
        logger.info("MongoDB pinged successfully.")

        # User indexes
        await db.users.create_index([("email", ASCENDING)], unique=True)
        # Workspace indexes
        await db.workspaces.create_index([("user_id", ASCENDING)])
        # Analysis indexes
        await db.analyses.create_index([("workspace_id", ASCENDING)])
        await db.analyses.create_index([("analysis_id", ASCENDING)], unique=True)
        await db.analyses.create_index([("session_id", ASCENDING)])  # legacy fallback
        # RAG Chat indexes
        await db.rag_chats.create_index([("workspace_id", ASCENDING)])
        await db.rag_chats.create_index([("session_id", ASCENDING)])  # legacy fallback

        # File metadata legacy compatibility
        await db.file_metadata.create_index([("session_id", ASCENDING)])
        
        logger.info("MongoDB indexes created successfully for restructured collections")
    except Exception as e:
        logger.error(f"Critical error during MongoDB initialization: {e}")
        raise e


async def close_database():
    global _client
    if _client:
        _client.close()
        _client = None
        logger.info("MongoDB connection closed")


# ─── Reference Type Helpers ───────────────────────────────────────────────────
def obj_id():
    return str(ObjectId())

# ─── Pydantic Models ──────────────────────────────────────────────────────────

class CustomBaseModel(BaseModel):
    # Base model config
    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True
    }

class User(CustomBaseModel):
    user_id: str = Field(default_factory=obj_id, alias="_id")
    name: str
    email: EmailStr
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Workspace(CustomBaseModel):
    workspace_id: str = Field(default_factory=obj_id, alias="_id")
    user_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Analysis(CustomBaseModel):
    analysis_id: str = Field(default_factory=obj_id, alias="_id")
    workspace_id: str 
    session_id: Optional[str] = None # Support legacy session
    analysis_type: str = "general"
    uploaded_file: Optional[Dict[str, Any]] = None # Includes name, path, size
    results: Dict[str, Any] = Field(default_factory=dict) # summary, stats, charts, etc.
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessage(CustomBaseModel):
    role: str
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = Field(default_factory=dict)

class RAGChatSession(CustomBaseModel):
    session_id: str = Field(default_factory=obj_id, alias="_id")
    workspace_id: str
    messages: List[ChatMessage] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Legacy backward compatibility types
class FileMetadata(CustomBaseModel):
    session_id: str
    file_name: str
    file_type: str
    file_path: str
    file_size: int
    processed: bool = False
    analysis_id: Optional[str] = None
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AnalysisResult(CustomBaseModel):
    analysis_id: str
    session_id: str
    file_name: str
    file_type: str
    summary: Dict[str, Any] = Field(default_factory=dict)
    statistics: Dict[str, Any] = Field(default_factory=dict)
    charts: List[Dict[str, Any]] = Field(default_factory=list)
    insights: List[Any] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ─── Database Operations (CRUD) ───────────────────────────────────────────────

async def create_user(user: User) -> str:
    db = get_database()
    try:
        doc = user.model_dump(by_alias=True)
        await db.users.insert_one(doc)
        logger.info(f"User created securely: {user.email}")
        return doc["_id"]
    except Exception as e:
        logger.error(f"Failed to create user {user.email}: {e}")
        raise

async def get_user_by_email(email: str) -> Optional[Dict]:
    db = get_database()
    return await db.users.find_one({"email": email})

async def create_workspace(workspace: Workspace) -> str:
    db = get_database()
    try:
        doc = workspace.model_dump(by_alias=True)
        await db.workspaces.insert_one(doc)
        logger.info(f"Workspace created: {workspace.name} for user: {workspace.user_id}")
        return doc["_id"]
    except Exception as e:
        logger.error(f"Failed to create workspace {workspace.name}: {e}")
        raise

async def get_workspaces_for_user(user_id: str) -> List[Dict]:
    db = get_database()
    cursor = db.workspaces.find({"user_id": user_id}).sort("created_at", DESCENDING)
    return await cursor.to_list(length=100)

async def store_analysis(analysis: Analysis) -> str:
    db = get_database()
    try:
        doc = analysis.model_dump(by_alias=True)
        await db.analyses.insert_one(doc)
        logger.info(f"Analysis stored successfully. ID: {doc['_id']}")
        return doc["_id"]
    except Exception as e:
        logger.error(f"Failed to store analysis: {e}")
        raise

async def get_analyses_for_workspace(workspace_id: str) -> List[Dict]:
    db = get_database()
    cursor = db.analyses.find({"workspace_id": workspace_id}).sort("created_at", DESCENDING)
    return await cursor.to_list(length=100)

# Single chat storage updating the session
async def store_chat_message(workspace_id: str, message: ChatMessage, session_id: str) -> str:
    db = get_database()
    try:
        msg_doc = message.model_dump()
        result = await db.rag_chats.update_one(
            {"_id": session_id, "workspace_id": workspace_id},
            {
                "$push": {"messages": msg_doc},
                "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
                "$set": {"updated_at": datetime.now(timezone.utc)}
            },
            upsert=True
        )
        logger.info(f"Chat message logged for session {session_id} in workspace {workspace_id}")
        return session_id
    except Exception as e:
        logger.error(f"Failed to store chat message for session {session_id}: {e}")
        raise

async def get_chat_session(workspace_id: str, session_id: str) -> Optional[Dict]:
    db = get_database()
    return await db.rag_chats.find_one({"_id": session_id, "workspace_id": workspace_id})


# ─── Legacy Migration & Compatibility Helpers ─────────────────────────────────

async def save_chat_message(message: ChatMessage) -> str:
    """Legacy save_chat_message for existing routes"""
    db = get_database()
    temp_workspace_id = "default_workspace"
    # Convert legacy payload mapping
    if hasattr(message, "session_id"):
        sess_id = message.session_id
    else:
        sess_id = getattr(message, "_id", "anon_session")
        
    m = ChatMessage(role=message.role, content=message.content, metadata=message.metadata)
    try:
        result = await db.chat_history.insert_one(message.model_dump()) # Legacy raw 
        await store_chat_message(temp_workspace_id, m, sess_id)
        return str(result.inserted_id)
    except Exception as e:
        logger.error(f"Legacy save_chat_message silent failure: {e}")
        return ""

async def get_chat_history(session_id: str, limit: int = 50) -> List[Dict]:
    db = get_database()
    cursor = db.rag_chats.find_one({"_id": session_id})
    if cursor:
        return cursor.get("messages", [])[-limit:]
    # Fallback to legacy
    cursor = db.chat_history.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", ASCENDING).limit(limit)
    return await cursor.to_list(length=limit)

async def save_analysis_result(result: AnalysisResult) -> str:
    db = get_database()
    doc = result.model_dump()
    try:
        await db.analysis_results.replace_one(
            {"analysis_id": result.analysis_id},
            doc,
            upsert=True
        )
        logger.info(f"Legacy save_analysis_result executed for {result.analysis_id}")
        # Mirror to new schema
        new_analysis = Analysis(
            _id=result.analysis_id,
            workspace_id="default_workspace",
            session_id=result.session_id,
            analysis_type="legacy_conversion",
            uploaded_file={"name": result.file_name, "type": result.file_type},
            results={
                "summary": result.summary,
                "statistics": result.statistics,
                "charts": result.charts,
                "insights": result.insights,
                "recommendations": result.recommendations
            }
        )
        await store_analysis(new_analysis)
    except Exception as e:
        logger.error(f"CRITICAL: Failed to save analysis result: {e}")
        raise
    return result.analysis_id

async def get_analysis_result(analysis_id: str) -> Optional[Dict]:
    db = get_database()
    return await db.analysis_results.find_one(
        {"analysis_id": analysis_id},
        {"_id": 0}
    )

async def get_session_analysis(session_id: str) -> Optional[Dict]:
    db = get_database()
    return await db.analysis_results.find_one(
        {"session_id": session_id},
        {"_id": 0},
        sort=[("created_at", DESCENDING)]
    )

async def save_file_metadata(metadata: FileMetadata) -> str:
    db = get_database()
    doc = metadata.model_dump()
    try:
        result = await db.file_metadata.insert_one(doc)
        logger.info(f"Legacy file metadata saved for file {metadata.file_name}")
        return str(result.inserted_id)
    except Exception as e:
        logger.error(f"Failed to save file metadata: {e}")
        raise

async def get_file_metadata(session_id: str) -> Optional[Dict]:
    db = get_database()
    return await db.file_metadata.find_one(
        {"session_id": session_id},
        {"_id": 0},
        sort=[("uploaded_at", DESCENDING)]
    )

async def update_file_metadata(session_id: str, update_data: Dict) -> None:
    db = get_database()
    try:
        result = await db.file_metadata.update_one(
            {"session_id": session_id},
            {"$set": update_data}
        )
        logger.info(f"File metadata updated for session {session_id}, matched {result.matched_count}")
    except Exception as e:
        logger.error(f"Failed to update metadata for {session_id}: {e}")
