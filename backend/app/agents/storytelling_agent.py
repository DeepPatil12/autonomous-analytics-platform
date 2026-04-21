"""
Storytelling Agent
Converts scored insights into a structured, LLM-narrated business storyline.

Rules enforced:
  - LLM may ONLY reference data provided in the scored insights
  - Returns structured JSON — no hallucination
  - Falls back to deterministic narration if LLM is unavailable
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.utils.insight_extractor import extract_insights
from app.utils.insight_scorer import score_insights, classify_severity

logger = logging.getLogger(__name__)

# ── LLM Prompt ────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a business intelligence narrator.
Your job is to convert data findings into a clear, professional business story.

STRICT RULES:
- ONLY reference the facts provided in <insights>. Do NOT invent data.
- Keep language executive-level and jargon-free.
- Be concise: 1-2 sentences per narration.
- Return ONLY valid JSON — no markdown fences, no preamble.

Output format:
{
  "headline": "one-line executive summary of the dataset story",
  "narrative_intro": "2-3 sentence opening that sets the business context",
  "node_narrations": ["narration for node 1", "narration for node 2", ...],
  "narrative_outro": "2-3 sentence closing with forward-looking statement"
}"""


def generate_storyline(
    analysis: Dict[str, Any],
    session_id: str,
    max_nodes: int = 7,
) -> Dict[str, Any]:
    """
    Main entry point.
    Runs: extract → score → LLM narrate → return StorylineResponse dict.
    """
    filename = analysis.get("filename", "dataset")
    logger.info(f"StorytellingAgent: Generating storyline for '{filename}'")

    # Step 1 — Deterministic extraction
    raw_insights = extract_insights(analysis)

    # Step 2 — Score and filter
    scored_nodes = score_insights(raw_insights, max_nodes=max_nodes)
    if not scored_nodes:
        return _empty_storyline(session_id, filename)

    # Step 3 — Add severity labels
    for node in scored_nodes:
        node["severity"] = classify_severity(node["score"])

    # Step 4 — LLM narration (wraps each node + generates intro/outro)
    narrated = _narrate_with_llm(scored_nodes, filename)

    # Step 5 — Assemble final response
    nodes_out = []
    for i, node in enumerate(scored_nodes):
        nodes_out.append({
            "position":  node["position"],
            "type":      node["type"],
            "title":     node["title"],
            "value":     node["value"],
            "detail":    node["detail"],
            "score":     node["score"],
            "severity":  node["severity"],
            "narration": narrated["node_narrations"][i] if i < len(narrated.get("node_narrations", [])) else node["detail"],
        })

    return {
        "session_id":       session_id,
        "filename":         filename,
        "headline":         narrated.get("headline", f"Business Analytics Story — {filename}"),
        "narrative_intro":  narrated.get("narrative_intro", ""),
        "nodes":            nodes_out,
        "narrative_outro":  narrated.get("narrative_outro", ""),
        "total_nodes":      len(nodes_out),
        "generated_at":     datetime.now(timezone.utc).isoformat(),
    }


def _narrate_with_llm(scored_nodes: List[Dict], filename: str) -> Dict:
    """Call LLM to generate narrative text. Falls back to deterministic if unavailable."""
    try:
        from app.utils.embedding_utils import get_llm
        from langchain_core.messages import SystemMessage, HumanMessage

        from app.utils.llm_invoke import invoke_llm

        llm = get_llm(temperature=0.4)

        # Build the insight summary to pass to LLM
        insight_lines = []
        for n in scored_nodes:
            insight_lines.append(
                f"[{n['position']}] {n['title']}: {n['value']} — {n['detail']}"
            )
        insights_text = "\n".join(insight_lines)

        prompt = f"""Dataset: {filename}
Number of nodes: {len(scored_nodes)}

<insights>
{insights_text}
</insights>

Generate the storyline JSON. node_narrations must have exactly {len(scored_nodes)} items, one per node above."""

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]
        response = invoke_llm(llm, messages)
        content  = response.content.strip()

        # Strip markdown code fences if present
        if content.startswith("```"):
            content = "\n".join(content.split("\n")[1:-1])

        return json.loads(content)

    except Exception as e:
        logger.warning(f"LLM narration failed ({e}), using deterministic fallback")
        return _deterministic_narration(scored_nodes, filename)


def _deterministic_narration(scored_nodes: List[Dict], filename: str) -> Dict:
    """Fallback: build narration from the detail field without LLM."""
    type_to_verb = {
        "trend":       "reveals a trend:",
        "anomaly":     "flags an issue:",
        "metric":      "shows that",
        "correlation": "identifies a relationship:",
        "category":    "highlights that",
        "data_quality":"notes a quality concern:",
        "overview":    "establishes context:",
        "distribution":"shows a distribution pattern:",
    }
    narrations = []
    for node in scored_nodes:
        verb = type_to_verb.get(node["type"], "indicates that")
        narrations.append(f"The data {verb} {node['detail']}")

    top_trend = next((n for n in scored_nodes if n["type"] == "trend"), None)
    headline  = (
        f"{filename}: {top_trend['title']} — {top_trend['value']}"
        if top_trend
        else f"Business Analytics Report — {filename}"
    )

    return {
        "headline":         headline,
        "narrative_intro":  (
            f"This analysis examines {filename} across {len(scored_nodes)} key dimensions. "
            f"The findings below represent the most significant patterns and insights detected."
        ),
        "node_narrations":  narrations,
        "narrative_outro":  (
            "Based on these findings, targeted actions in the areas highlighted above "
            "are recommended to drive measurable business improvement."
        ),
    }


def _empty_storyline(session_id: str, filename: str) -> Dict:
    return {
        "session_id":       session_id,
        "filename":         filename,
        "headline":         "Insufficient data for storyline generation",
        "narrative_intro":  "No significant insights were detected in this dataset.",
        "nodes":            [],
        "narrative_outro":  "Try uploading a dataset with more records for a richer analysis.",
        "total_nodes":      0,
        "generated_at":     datetime.now(timezone.utc).isoformat(),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# DOCUMENT STORYLINE (unstructured: PDF / DOCX / TXT)
# All functions below are NEW additions. Existing code above is untouched.
# ═══════════════════════════════════════════════════════════════════════════════

DOCUMENT_SYSTEM_PROMPT = """You are a business document narrator.
You will receive structured insights extracted from a document.
Your job is to write a coherent, professional business storyline.

RULES:
- ONLY use the provided insights. Do NOT invent content.
- Keep language executive-level and accessible.
- Be concise: 1-2 sentences per node narration.
- Return ONLY valid JSON — no markdown fences, no preamble.

Output format:
{
  "headline": "one-line summary of what this document is about and its significance",
  "narrative_intro": "2-3 sentence opening that frames the document's purpose and context",
  "node_narrations": ["narration for node 1", "narration for node 2", ...],
  "narrative_outro": "2-3 sentence closing with forward-looking or action-oriented statement"
}"""


def generate_document_storyline(
    session_id: str,
    filename: str,
    retrieval_agent,
    document_chunks: int = 0,
    text_char_count: int = 0,
    max_nodes: int = 7,
) -> Dict[str, Any]:
    """
    Generate a storyline for an unstructured document (PDF / DOCX / TXT).

    Flow:
      document_insight_extractor → score/select nodes → LLM narrate → return
    """
    from app.utils.document_insight_extractor import extract_document_insights
    from app.utils.insight_scorer import classify_severity

    logger.info(f"StorytellingAgent (doc): Generating storyline for '{filename}'")

    # Step 1 — Extract structured insights from document
    doc_data = extract_document_insights(
        session_id=session_id,
        filename=filename,
        retrieval_agent=retrieval_agent,
        document_chunks=document_chunks,
        text_char_count=text_char_count,
    )

    # Step 2 — Build storyline nodes from doc_data
    raw_nodes = _build_document_nodes(doc_data, max_nodes)

    if not raw_nodes:
        return _empty_storyline(session_id, filename)

    # Step 3 — Add position and severity
    for i, node in enumerate(raw_nodes):
        node["position"] = i + 1
        node["severity"] = classify_severity(node.get("score", 0.6))

    # Step 4 — LLM narration
    narrated = _narrate_document_with_llm(raw_nodes, doc_data, filename)

    # Step 5 — Assemble response
    nodes_out = []
    for i, node in enumerate(raw_nodes):
        nodes_out.append({
            "position":  node["position"],
            "type":      node["type"],
            "title":     node["title"],
            "value":     node["value"],
            "detail":    node["detail"],
            "score":     node.get("score", 0.6),
            "severity":  node["severity"],
            "narration": (
                narrated["node_narrations"][i]
                if i < len(narrated.get("node_narrations", []))
                else node["detail"]
            ),
        })

    return {
        "session_id":       session_id,
        "filename":         filename,
        "headline":         narrated.get("headline", f"Document Analysis — {filename}"),
        "narrative_intro":  narrated.get("narrative_intro", ""),
        "nodes":            nodes_out,
        "narrative_outro":  narrated.get("narrative_outro", ""),
        "total_nodes":      len(nodes_out),
        "generated_at":     datetime.now(timezone.utc).isoformat(),
    }


def _build_document_nodes(doc_data: Dict, max_nodes: int) -> List[Dict]:
    """Convert doc_data fields into storyline node dicts."""
    nodes = []

    # Node 1 — Document Overview (always first)
    overview = doc_data.get("document_overview", {})
    word_est = overview.get("word_estimate", 0)
    page_est = overview.get("page_estimate", 1)
    nodes.append({
        "type":   "overview",
        "title":  "Document Overview",
        "value":  f"~{word_est:,} words  ·  ~{page_est} pages  ·  {overview.get('file_type','DOC')}",
        "detail": doc_data.get("executive_summary", ""),
        "score":  0.5,
    })

    # Node 2 — Executive Summary as a node
    summary = doc_data.get("executive_summary", "")
    if summary:
        nodes.append({
            "type":   "summary",
            "title":  "Executive Summary",
            "value":  summary[:120] + ("…" if len(summary) > 120 else ""),
            "detail": summary,
            "score":  0.85,
        })

    # Nodes 3+ — Key Themes (up to 4)
    for theme in doc_data.get("key_themes", [])[:4]:
        nodes.append({
            "type":   "theme",
            "title":  theme.get("title", "Key Theme"),
            "value":  theme.get("description", "")[:100],
            "detail": theme.get("description", ""),
            "score":  0.75,
        })

    # Node — Key Data / Numbers (if any)
    numbers = doc_data.get("key_data_and_numbers", [])
    if numbers:
        nodes.append({
            "type":   "metric",
            "title":  "Key Data & Figures",
            "value":  numbers[0] if numbers else "See detail",
            "detail": "\n".join(f"• {n}" for n in numbers[:5]),
            "score":  0.8,
        })

    # Node — Conclusions
    conclusions = doc_data.get("conclusions", [])
    if conclusions:
        nodes.append({
            "type":   "finding",
            "title":  "Key Conclusions",
            "value":  conclusions[0] if conclusions else "",
            "detail": "\n".join(f"• {c}" for c in conclusions[:4]),
            "score":  0.9,
        })

    # Node — Recommendations
    recs = doc_data.get("recommendations", [])
    if recs:
        nodes.append({
            "type":   "recommendation",
            "title":  "Recommendations",
            "value":  recs[0] if recs else "",
            "detail": "\n".join(f"• {r}" for r in recs[:4]),
            "score":  0.88,
        })

    return nodes[:max_nodes]


def _narrate_document_with_llm(nodes: List[Dict], doc_data: Dict, filename: str) -> Dict:
    """LLM narration for document storyline. Falls back to deterministic."""
    try:
        from app.utils.embedding_utils import get_llm
        from langchain_core.messages import SystemMessage, HumanMessage

        from app.utils.llm_invoke import invoke_llm
        
        llm = get_llm(temperature=0.4)

        insight_lines = [
            f"[{n['position']}] {n['title']}: {n['value']} — {n['detail'][:200]}"
            for n in nodes
        ]
        insights_text = "\n".join(insight_lines)

        prompt = f"""Document: {filename}
Executive Summary: {doc_data.get('executive_summary', '')}

<insights>
{insights_text}
</insights>

Generate the storyline JSON. node_narrations must have exactly {len(nodes)} items."""

        messages = [
            SystemMessage(content=DOCUMENT_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]
        response = invoke_llm(llm, messages)
        content  = response.content.strip()
        if content.startswith("```"):
            content = "\n".join(content.split("\n")[1:-1])
        return json.loads(content)

    except Exception as e:
        logger.warning(f"LLM document narration failed ({e}), using fallback")
        return _deterministic_document_narration(nodes, filename)


def _deterministic_document_narration(nodes: List[Dict], filename: str) -> Dict:
    """Deterministic fallback narration for documents."""
    type_to_intro = {
        "overview":       "The document establishes context:",
        "summary":        "At its core, the document states:",
        "theme":          "A key theme identified is:",
        "metric":         "The document presents specific data:",
        "finding":        "The analysis concludes:",
        "recommendation": "The document recommends:",
    }
    narrations = [
        f"{type_to_intro.get(n['type'], 'The document covers:')} {n['detail'][:150]}"
        for n in nodes
    ]
    return {
        "headline":        f"Document Intelligence Report — {filename}",
        "narrative_intro": (
            f"This analysis covers the document '{filename}' across {len(nodes)} key dimensions. "
            f"The storyline below sequences the most significant content in order of importance."
        ),
        "node_narrations": narrations,
        "narrative_outro": (
            "Review the recommendations and conclusions above to determine "
            "the most impactful actions to take based on this document."
        ),
    }
