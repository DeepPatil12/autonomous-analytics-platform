"""
Configuration management for the Autonomous Business Analytics Platform.
Reads from environment variables with sensible defaults.
"""

import os
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from functools import lru_cache

# Find the backend directory (where .env is expected)
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(BACKEND_DIR, ".env")

class Settings(BaseSettings):
    # LLM Configuration
    llm_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_embedding_model: str = "text-embedding-3-small"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"

    # Groq (FREE) — https://console.groq.com
    groq_api_key: str = ""
    groq_model: str = "llama3-8b-8192"

    # Ollama (FREE local) — https://ollama.com
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "analytics_platform"

    # ChromaDB
    chromadb_path: str = os.path.join(BACKEND_DIR, "data", "vector_store")

    # File Upload
    upload_dir: str = os.path.join(BACKEND_DIR, "data", "uploads")
    max_file_size_mb: int = 50

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:3000"
    secret_key: str = "change-this-in-production"

    model_config = ConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# Ensure required directories exist
os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(settings.chromadb_path, exist_ok=True)
