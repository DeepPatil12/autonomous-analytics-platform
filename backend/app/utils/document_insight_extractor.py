"""
Document Insight Extractor
Pulls broad chunks from ChromaDB and uses LLM to extract structured,
presentation-ready insights from unstructured documents (PDF, DOCX, TXT).

Returns a `doc_data` dict that both the storytelling agent and
presentation agent consume — same shape regardless of document type.
"""

import json
import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# ── LLM extraction prompt ─────────────────────────────────────────────────────

EXTRACTION_PROMPT = """You are a business document analyst.
You will receive excerpts from a document. Your job is to extract key insights.

RULES:
- ONLY use information present in the excerpts. Do NOT invent facts.
- Be concise and precise.
- Return ONLY valid JSON — no markdown fences, no preamble.

Return this exact JSON structure:
{
  "executive_summary": "2-3 sentence overview of what this document is about and its main purpose",
  "key_themes": [
    {"title": "Theme Name", "description": "1-2 sentence description of this theme from the document"},
    ... (3 to 6 themes)
  ],
  "main_points": [
    "Key point 1 from the document",
    "Key point 2 from the document",
    ... (4 to 7 points)
  ],
  "key_data_and_numbers": [
    "Any specific statistic, number, date, or metric found in the document",
    ... (up to 5 items, empty list if none found)
  ],
  "conclusions": [
    "Conclusion or finding stated in the document",
    ... (2 to 4 items)
  ],
  "recommendations": [
    "Action or recommendation stated or implied in the document",
    ... (2 to 4 items)
  ],
  "next_steps": [
    "Immediate action implied by the document",
    ... (2 to 4 items)
  ]
}"""


# ── Broad retrieval queries used to pull representative chunks ────────────────

BROAD_QUERIES = [
    "main purpose summary overview introduction",
    "key findings conclusions results",
    "recommendations actions next steps",
    "important data numbers statistics figures",
    "themes topics subjects covered",
]


def extract_document_insights(
    session_id: str,
    filename: str,
    retrieval_agent,
    document_chunks: int = 0,
    text_char_count: int = 0,
) -> Dict[str, Any]:
    """
    Main entry point for document insight extraction.

    Steps:
      1. Run multiple broad queries against ChromaDB to pull representative chunks
      2. Deduplicate and rank by similarity
      3. Send top chunks to LLM for structured extraction
      4. Return doc_data dict

    Args:
        session_id:       active session ID (used to find ChromaDB collection)
        filename:         original document filename
        retrieval_agent:  RetrievalAgent instance from orchestrator
        document_chunks:  total chunks indexed (for metadata)
        text_char_count:  character count of original text (for metadata)

    Returns:
        doc_data dict consumed by storytelling_agent and presentation_agent
    """
    logger.info(f"DocumentInsightExtractor: Extracting from '{filename}' (session={session_id})")

    # Step 1 — Retrieve broad representative chunks
    all_chunks = _retrieve_broad_chunks(retrieval_agent, session_id)

    if not all_chunks:
        logger.warning("No chunks retrieved — returning minimal doc_data")
        return _minimal_doc_data(session_id, filename, document_chunks, text_char_count)

    # Step 2 — Build context text for LLM (cap at ~6000 chars to stay in token budget)
    context_text = _build_context(all_chunks, max_chars=6000)

    # Step 3 — LLM extraction
    extracted = _extract_with_llm(context_text, filename)

    # Step 4 — Assemble final doc_data
    ext = filename.rsplit(".", 1)[-1].upper() if "." in filename else "DOC"
    return {
        "filename":           filename,
        "file_ext":           ext,
        "session_id":         session_id,
        "document_overview": {
            "filename":       filename,
            "file_type":      ext,
            "char_count":     text_char_count,
            "chunks_indexed": document_chunks,
            "word_estimate":  text_char_count // 5 if text_char_count else 0,
            "page_estimate":  max(1, text_char_count // 3000) if text_char_count else 1,
        },
        "executive_summary":   extracted.get("executive_summary", "Document analysis complete."),
        "key_themes":          extracted.get("key_themes", []),
        "main_points":         extracted.get("main_points", []),
        "key_data_and_numbers":extracted.get("key_data_and_numbers", []),
        "conclusions":         extracted.get("conclusions", []),
        "recommendations":     extracted.get("recommendations", []),
        "next_steps":          extracted.get("next_steps", []),
        "top_chunks":          all_chunks[:5],  # kept for storyline node detail
    }


# ── Private helpers ───────────────────────────────────────────────────────────

def _retrieve_broad_chunks(retrieval_agent, session_id: str) -> List[Dict]:
    """Run multiple queries and deduplicate results by content."""
    seen_content = set()
    all_chunks   = []

    for query in BROAD_QUERIES:
        try:
            chunks = retrieval_agent.retrieve(
                query=query,
                session_id=session_id,
                n_results=4,
            )
            for chunk in chunks:
                content_key = chunk["content"][:100]  # first 100 chars as dedup key
                if content_key not in seen_content:
                    seen_content.add(content_key)
                    all_chunks.append(chunk)
        except Exception as e:
            logger.warning(f"Retrieval failed for query '{query}': {e}")
            continue

    # Sort by similarity descending
    all_chunks.sort(key=lambda x: x.get("similarity", 0), reverse=True)
    return all_chunks


def _build_context(chunks: List[Dict], max_chars: int = 6000) -> str:
    """Concatenate chunk content up to max_chars."""
    parts = []
    total = 0
    for i, chunk in enumerate(chunks):
        content = chunk.get("content", "").strip()
        if not content:
            continue
        part = f"[Excerpt {i+1}]\n{content}"
        if total + len(part) > max_chars:
            # Add truncated version if we have space for at least 200 chars
            remaining = max_chars - total
            if remaining > 200:
                parts.append(part[:remaining] + "…")
            break
        parts.append(part)
        total += len(part)

    return "\n\n---\n\n".join(parts)


def _extract_with_llm(context_text: str, filename: str) -> Dict:
    """Call LLM with the document context. Falls back to deterministic on failure."""
    try:
        from app.utils.embedding_utils import get_llm
        from langchain_core.messages import SystemMessage, HumanMessage

        llm = get_llm(temperature=0.3)

        prompt = f"""Document: {filename}

<excerpts>
{context_text}
</excerpts>

Extract the structured insights from this document as specified."""

        messages = [
            SystemMessage(content=EXTRACTION_PROMPT),
            HumanMessage(content=prompt),
        ]
        response = llm.invoke(messages)
        content  = response.content.strip()

        if content.startswith("```"):
            content = "\n".join(content.split("\n")[1:-1])

        return json.loads(content)

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error in document extraction: {e}")
        return _deterministic_extraction(context_text, filename)
    except Exception as e:
        logger.warning(f"LLM extraction failed ({e}), using deterministic fallback")
        return _deterministic_extraction(context_text, filename)


def _deterministic_extraction(context_text: str, filename: str) -> Dict:
    """Simple fallback: split context into sentences and use as points."""
    # Extract sentences as main points
    sentences = [s.strip() for s in context_text.replace("\n", " ").split(". ") if len(s.strip()) > 30]
    main_points = sentences[:6]

    return {
        "executive_summary": f"Content extracted from {filename}. Configure LLM for AI-powered analysis.",
        "key_themes": [
            {"title": "Document Content", "description": f"Extracted from {filename}"}
        ],
        "main_points":          main_points or ["Document content indexed for retrieval."],
        "key_data_and_numbers": [],
        "conclusions":          ["Review full document for detailed conclusions."],
        "recommendations":      ["Configure LLM API key for AI-powered recommendations."],
        "next_steps":           ["Review document content", "Ask questions via the chat interface"],
    }


def _minimal_doc_data(session_id: str, filename: str, chunks: int, chars: int) -> Dict:
    """Return when no chunks can be retrieved."""
    return {
        "filename":            filename,
        "file_ext":            filename.rsplit(".", 1)[-1].upper() if "." in filename else "DOC",
        "session_id":          session_id,
        "document_overview":   {"filename": filename, "chunks_indexed": chunks, "char_count": chars},
        "executive_summary":   "Document was indexed but no content could be retrieved for analysis.",
        "key_themes":          [],
        "main_points":         ["Re-upload the document to regenerate insights."],
        "key_data_and_numbers":[],
        "conclusions":         [],
        "recommendations":     [],
        "next_steps":          ["Re-upload document"],
        "top_chunks":          [],
    }
