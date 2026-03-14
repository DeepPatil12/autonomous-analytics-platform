"""
MongoDB models and database connection management.
Handles chat history, analysis results, and file metadata persistence.
"""

import motor.motor_asyncio
from pymongo import ASCENDING, DESCENDING
from datetime import datetime
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, Field
from bson import ObjectId
import logging

from app.config import settings

logger = logging.getLogger(__name__)

# ─── MongoDB Client ───────────────────────────────────────────────────────────

_client: Optional[motor.motor_asyncio.AsyncIOMotorClient] = None
_db = None


def get_database():
    global _client, _db
    if _client is None:
        _client = motor.motor_asyncio.AsyncIOMotorClient(settings.mongodb_uri)
        _db = _client[settings.mongodb_database]
    return _db


async def init_indexes():
    """Create MongoDB indexes for performance."""
    db = get_database()
    try:
        await db.chat_history.create_index([("session_id", ASCENDING), ("timestamp", DESCENDING)])
        await db.analysis_results.create_index([("session_id", ASCENDING)])
        await db.analysis_results.create_index([("analysis_id", ASCENDING)], unique=True)
        await db.file_metadata.create_index([("session_id", ASCENDING)])
        logger.info("MongoDB indexes created successfully")
    except Exception as e:
        logger.warning(f"Index creation warning (may already exist): {e}")


async def close_database():
    global _client
    if _client:
        _client.close()
        _client = None


# ─── Pydantic Models ──────────────────────────────────────────────────────────

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")


class ChatMessage(BaseModel):
    session_id: str
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AnalysisResult(BaseModel):
    analysis_id: str
    session_id: str
    file_name: str
    file_type: str
    summary: Dict[str, Any] = Field(default_factory=dict)
    statistics: Dict[str, Any] = Field(default_factory=dict)
    charts: List[Dict[str, Any]] = Field(default_factory=list)
    insights: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FileMetadata(BaseModel):
    session_id: str
    file_name: str
    file_type: str
    file_path: str
    file_size: int
    processed: bool = False
    analysis_id: Optional[str] = None
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)


# ─── Database Operations ──────────────────────────────────────────────────────

async def save_chat_message(message: ChatMessage) -> str:
    db = get_database()
    doc = message.dict()
    result = await db.chat_history.insert_one(doc)
    return str(result.inserted_id)


async def get_chat_history(session_id: str, limit: int = 50) -> List[Dict]:
    db = get_database()
    cursor = db.chat_history.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", ASCENDING).limit(limit)
    return await cursor.to_list(length=limit)


async def save_analysis_result(result: AnalysisResult) -> str:
    db = get_database()
    doc = result.dict()
    await db.analysis_results.replace_one(
        {"analysis_id": result.analysis_id},
        doc,
        upsert=True
    )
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
    doc = metadata.dict()
    result = await db.file_metadata.insert_one(doc)
    return str(result.inserted_id)


async def get_file_metadata(session_id: str) -> Optional[Dict]:
    db = get_database()
    return await db.file_metadata.find_one(
        {"session_id": session_id},
        {"_id": 0},
        sort=[("uploaded_at", DESCENDING)]
    )


async def update_file_metadata(session_id: str, update_data: Dict) -> None:
    db = get_database()
    await db.file_metadata.update_one(
        {"session_id": session_id},
        {"$set": update_data}
    )
