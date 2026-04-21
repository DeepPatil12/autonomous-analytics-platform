"""
Embedding utilities — LLM and Embedding provider factory.

Supported providers:
  - openai   → GPT-4o + text-embedding-3-small  (paid)
  - gemini   → gemini-1.5-flash + embedding-001  (FREE, no credit card)
  - groq     → llama3-8b-8192 + HuggingFace embeddings (FREE)
  - ollama   → local llama3 + nomic-embed-text   (FREE, runs locally)

Change provider by setting LLM_PROVIDER in your .env file.
Embeddings and LLM are configured independently below.
"""

import logging
import hashlib
from typing import List
from app.config import settings
from app.utils.debug_log import log_event

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# NOTE ON GEMINI MODEL NAMES
# Do not "auto-upgrade" user-provided model names. Gemini model availability
# differs across accounts/regions and silently changing names can create 404/400s.
# ─────────────────────────────────────────────────────────────────────────────


# ─────────────────────────────────────────────────────────────────────────────
# LLM FACTORY
# Returns a LangChain chat model based on LLM_PROVIDER in .env
# ─────────────────────────────────────────────────────────────────────────────

def get_llm(temperature: float = 0.3):
    """
    Returns the configured LLM instance.

    Set LLM_PROVIDER in .env to one of:
      openai | gemini | groq | ollama
    """
    provider = settings.llm_provider.lower()
    logger.info(f"Loading LLM provider: {provider}")

    # ── OpenAI (paid) ─────────────────────────────────────────────────────────
    if provider == "openai":
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set in .env")
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.openai_model,             # default: gpt-4o
            temperature=temperature,
            openai_api_key=settings.openai_api_key,
            max_tokens=4096,
        )

    # ── Google Gemini (FREE — 15 req/min, no credit card) ────────────────────
    elif provider == "gemini":
        # #region agent log
        log_event(
            hypothesisId="H1",
            runId="pre-fix",
            location="backend/app/utils/embedding_utils.py:get_llm",
            message="Initializing Gemini LLM",
            data={
                "provider": provider,
                "gemini_model": settings.gemini_model,
                "has_gemini_key": bool(settings.gemini_api_key),
            },
        )
        # #endregion
        if not settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set in .env\n"
                "Get a free key at: https://aistudio.google.com/app/apikey"
            )
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError:
            raise ImportError("Run: pip install langchain-google-genai")

        model_name = settings.gemini_model or "gemini-1.5-flash"
        return ChatGoogleGenerativeAI(
            model=model_name,
            temperature=temperature,
            google_api_key=settings.gemini_api_key,
            convert_system_message_to_human=True,
            max_output_tokens=4096,
            max_retries=1, # Disable long internal retries
        )

    # ── Groq (FREE — 14,400 req/day, fastest inference) ──────────────────────
    elif provider == "groq":
        groq_key = getattr(settings, "groq_api_key", "")
        if not groq_key:
            raise ValueError(
                "GROQ_API_KEY is not set in .env\n"
                "Get a free key at: https://console.groq.com"
            )
        try:
            from langchain_groq import ChatGroq
        except ImportError:
            raise ImportError("Run: pip install langchain-groq")
        groq_model = getattr(settings, "groq_model", "llama3-8b-8192")
        return ChatGroq(
            model=groq_model,                        # llama3-8b-8192 | mixtral-8x7b-32768
            temperature=temperature,
            groq_api_key=groq_key,
            max_tokens=4096,
        )

    # ── Ollama (FREE — 100% local, no internet needed) ───────────────────────
    elif provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
        except ImportError:
            try:
                from langchain_community.chat_models import ChatOllama
            except ImportError:
                raise ImportError(
                    "Run: pip install langchain-ollama  OR  pip install langchain-community"
                )
        ollama_model = getattr(settings, "ollama_model", "llama3")
        ollama_base  = getattr(settings, "ollama_base_url", "http://localhost:11434")
        return ChatOllama(
            model=ollama_model,                      # llama3 | mistral | phi3
            temperature=temperature,
            base_url=ollama_base,
        )

    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER: '{provider}'. "
            "Choose from: openai | gemini | groq | ollama"
        )


# ─────────────────────────────────────────────────────────────────────────────
# EMBEDDING FACTORY
# Returns a LangChain embedding model for ChromaDB vector storage.
# Only used when uploading PDF / DOCX / TXT (RAG pipeline).
# ─────────────────────────────────────────────────────────────────────────────

def get_embedding_function():
    """
    Returns the configured embedding function.

    Chosen automatically based on LLM_PROVIDER:
      openai  → OpenAI text-embedding-3-small
      gemini  → Google embedding-001
      groq    → HuggingFace all-MiniLM-L6-v2 (local, free)
      ollama  → Ollama nomic-embed-text (local, free)
      default → HuggingFace all-MiniLM-L6-v2 (local, free fallback)
    """
    provider = settings.llm_provider.lower()

    # ── OpenAI embeddings ─────────────────────────────────────────────────────
    if provider == "openai" and settings.openai_api_key:
        from langchain_openai import OpenAIEmbeddings
        logger.info("Using OpenAI embeddings: text-embedding-3-small")
        return OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            openai_api_key=settings.openai_api_key,
        )

    # ── Google Gemini embeddings (FREE) ───────────────────────────────────────
    elif provider == "gemini" and settings.gemini_api_key:
        logger.info("Defaulting to HuggingFace embeddings for Gemini to prevent 404 block errors.")
        # Fall back to HuggingFace because Gemini embeddings often return 404 on free tiers

    # ── Ollama local embeddings (FREE, no internet) ────────────────────────────
    elif provider == "ollama":
        try:
            from langchain_ollama import OllamaEmbeddings
            ollama_base = getattr(settings, "ollama_base_url", "http://localhost:11434")
            logger.info("Using Ollama embeddings: nomic-embed-text")
            return OllamaEmbeddings(
                model="nomic-embed-text",
                base_url=ollama_base,
            )
        except ImportError:
            logger.warning("langchain-ollama not installed. Falling back to HuggingFace.")

    # ── HuggingFace local embeddings (FREE fallback — no API key needed) ──────
    logger.info("Using HuggingFace local embeddings: all-MiniLM-L6-v2")
    return _get_huggingface_embeddings()


def _get_huggingface_embeddings():
    """
    Local HuggingFace sentence-transformers embeddings.
    No API key needed. Downloads ~90MB model on first run, then cached.
    """
    from langchain_huggingface import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


# ─────────────────────────────────────────────────────────────────────────────
# UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def generate_session_collection_name(session_id: str) -> str:
    """Generate a valid ChromaDB collection name from session_id."""
    clean = hashlib.md5(session_id.encode()).hexdigest()[:16]
    return f"session_{clean}"


def chunk_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[str]:
    """Split text into overlapping chunks for retrieval."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    return splitter.split_text(text)
