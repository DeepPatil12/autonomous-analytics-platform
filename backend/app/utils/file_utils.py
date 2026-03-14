"""
File utility functions for managing uploads, type detection,
and file path operations.
"""

import os
import uuid
import shutil
import logging
from pathlib import Path
from typing import Optional, Tuple
from fastapi import UploadFile

from app.config import settings

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {
    "structured": [".csv", ".xlsx", ".xls"],
    "unstructured": [".pdf", ".docx", ".txt"]
}

ALL_SUPPORTED = (
    SUPPORTED_EXTENSIONS["structured"] + SUPPORTED_EXTENSIONS["unstructured"]
)


def detect_file_type(filename: str) -> Tuple[str, str]:
    """
    Detect file type and category from filename.
    Returns (extension, category) where category is 'structured' or 'unstructured'.
    """
    ext = Path(filename).suffix.lower()
    if ext in SUPPORTED_EXTENSIONS["structured"]:
        return ext, "structured"
    elif ext in SUPPORTED_EXTENSIONS["unstructured"]:
        return ext, "unstructured"
    else:
        raise ValueError(f"Unsupported file type: {ext}. Supported: {ALL_SUPPORTED}")


def get_safe_filename(original_filename: str) -> str:
    """Generate a safe, unique filename for storage."""
    ext = Path(original_filename).suffix.lower()
    unique_id = uuid.uuid4().hex[:12]
    safe_name = Path(original_filename).stem
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in safe_name)
    return f"{safe_name}_{unique_id}{ext}"


async def save_upload_file(upload_file: UploadFile, session_id: str) -> Tuple[str, str]:
    """
    Save an uploaded file to disk.
    Returns (file_path, safe_filename).
    """
    session_dir = Path(settings.upload_dir) / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    safe_name = get_safe_filename(upload_file.filename)
    file_path = session_dir / safe_name

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)
        logger.info(f"Saved file: {file_path} ({file_path.stat().st_size} bytes)")
        return str(file_path), safe_name
    except Exception as e:
        logger.error(f"Failed to save upload: {e}")
        raise


def get_file_size(file_path: str) -> int:
    """Get file size in bytes."""
    return Path(file_path).stat().st_size


def cleanup_session_files(session_id: str) -> None:
    """Remove all files for a given session."""
    session_dir = Path(settings.upload_dir) / session_id
    if session_dir.exists():
        shutil.rmtree(session_dir)
        logger.info(f"Cleaned up session files: {session_id}")


def format_file_size(size_bytes: int) -> str:
    """Format bytes into human-readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024**2):.1f} MB"
    return f"{size_bytes / (1024**3):.1f} GB"
