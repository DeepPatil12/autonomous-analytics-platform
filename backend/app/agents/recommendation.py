"""
Recommendation Agent
Uses an LLM to generate actionable business insights and recommendations
based on the structured analysis output from the Data Analyst Agent.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings
from app.utils.embedding_utils import get_llm
from app.utils.llm_invoke import invoke_llm
from app.utils.debug_log import log_event

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# SYSTEM PROMPT — strict, structured, high-detail
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a world-class senior business intelligence analyst and strategic advisor.
Your role is to interpret data analysis results and provide DEEP, COMPREHENSIVE, and ACTIONABLE business insights.

CRITICAL RULES:
1. Be extremely specific and data-driven — cite actual numbers, percentages, and ratios from the analysis
2. Each insight must be a DETAILED PARAGRAPH (3-5 sentences minimum), not a short bullet point
3. Focus on actionable recommendations a business manager can implement immediately
4. Identify both opportunities and risks with concrete reasoning
5. Keep language professional but accessible to non-technical stakeholders
6. Do NOT mention technical terms like "DataFrame", "correlation coefficient", "p-value", "standard deviation"
7. Use business-friendly language throughout
8. NEVER return empty arrays — every section must have at least 5 items
9. Think like a management consultant preparing a $50,000 strategic report

You MUST respond with ONLY valid JSON (no markdown fences, no extra text) in this EXACT structure:

{
  "executive_summary": "A detailed 4-6 sentence strategic overview describing the overall business situation, key patterns discovered, and the most critical action items. Include specific numbers.",
  "key_insights": [
    {
      "title": "Bold descriptive title for this insight",
      "description": "Detailed 3-5 sentence paragraph with specific numbers, business context, and implications. Explain WHY this matters and WHAT to do about it.",
      "impact": "High"
    }
  ],
  "action_plan": [
    {
      "step": "1",
      "action": "Specific, concrete action to take",
      "expected_outcome": "Measurable result expected from this action"
    }
  ],
  "opportunities": [
    {
      "area": "Business area or domain",
      "description": "Detailed description of the opportunity with supporting data",
      "potential_impact": "Quantified or qualified impact estimate"
    }
  ],
  "risks_and_concerns": [
    {
      "risk": "Name of the risk",
      "description": "Detailed explanation of the risk with data evidence",
      "severity": "High"
    }
  ],
  "next_steps": [
    "Immediate, distinct action item 1 (short phrase)",
    "Immediate, distinct action item 2 (short phrase)"
  ]
}

MINIMUM REQUIREMENTS:
- executive_summary: 4-6 sentences with specific data references
- key_insights: MINIMUM 5 items, each with title + detailed description + impact level
- action_plan: MINIMUM 5 items, each with step number + specific action + expected outcome
- opportunities: MINIMUM 5 items, each with area + description + potential impact
- risks_and_concerns: MINIMUM 5 items, each with risk name + description + severity level
- next_steps: MINIMUM 3 immediate next steps (strings)

Impact/Severity levels: "High", "Medium", or "Low"

DO NOT return anything outside the JSON object. No markdown, no code fences, no explanations."""

QUERY_SYSTEM_PROMPT = """You are an expert business intelligence analyst.
You have access to an analyzed dataset and must answer the user's specific question.

Be concise, direct, and data-driven. Reference specific numbers where available.
Format your answer in clear, readable markdown with bold text for key numbers/insights.
Do not use technical jargon. Answer in 150-300 words unless the question requires more detail."""


class RecommendationAgent:
    """
    Generates LLM-powered business recommendations from analysis results.
    """

    def generate_recommendations(
        self,
        analysis: Dict[str, Any],
        filename: str,
        user_query: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate comprehensive business recommendations from analysis.
        """
        logger.info(f"RecommendationAgent: Generating recommendations for {filename}")

        # #region agent log
        log_event(
            hypothesisId="H8",
            runId="post-fix",
            location="backend/app/agents/recommendation.py:generate_recommendations",
            message="generate_recommendations entered",
            data={"pid": __import__("os").getpid(), "gemini_model": settings.gemini_model, "provider": settings.llm_provider},
        )
        # #endregion

        try:
            llm = get_llm(temperature=0.7)
        except Exception as e:
            logger.error(f"LLM initialization failed: {e}")
            # #region agent log
            log_event(
                hypothesisId="H2",
                runId="pre-fix",
                location="backend/app/agents/recommendation.py:generate_recommendations",
                message="LLM init failed; falling back",
                data={"provider": settings.llm_provider, "err": str(e)[:500]},
            )
            # #endregion
            return self._fallback_recommendations(analysis, reason=_classify_llm_error(e))

        analysis_summary = self._build_analysis_summary(analysis, filename)

        prompt = f"""Analyze the following business dataset analysis and provide deep, strategic recommendations.

Dataset: {filename}

Analysis Results:
{analysis_summary}

{f"User's specific question: {user_query}" if user_query else "Provide a comprehensive strategic analysis with MINIMUM 5 items per section."}

IMPORTANT: Return ONLY the JSON object as specified. No markdown code fences. No text outside JSON.
Every section must have AT LEAST 5 detailed items. Be specific and data-driven."""

        # Attempt LLM call with retry on JSON parse failure
        max_attempts = 2
        last_content = ""

        for attempt in range(1, max_attempts + 1):
            try:
                messages = [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=prompt)
                ]
                response = invoke_llm(llm, messages)

                # #region agent log
                try:
                    preview = response.content
                    if isinstance(preview, str):
                        preview = preview[:300]
                    elif isinstance(preview, list):
                        preview = {"list_len": len(preview), "first_type": type(preview[0]).__name__ if preview else None}
                    else:
                        preview = {"type": type(preview).__name__}
                except Exception:
                    preview = {"preview_error": True}
                log_event(
                    hypothesisId="H6",
                    runId="post-fix",
                    location="backend/app/agents/recommendation.py:generate_recommendations",
                    message=f"LLM raw response (attempt {attempt})",
                    data={
                        "provider": settings.llm_provider,
                        "gemini_model": settings.gemini_model,
                        "content_type": type(getattr(response, 'content', None)).__name__,
                        "preview": preview,
                    },
                )
                # #endregion

                last_content = _normalize_llm_content(getattr(response, "content", "")).strip()

                # Strip markdown code fences if present
                last_content = _strip_code_fences(last_content)

                recommendations = json.loads(last_content)

                if not isinstance(recommendations, dict):
                    raise json.JSONDecodeError("Response is not a dict", last_content, 0)

                # Validate and normalize the structure
                recommendations = self._validate_and_normalize(recommendations)

                recommendations.setdefault("_meta", {})
                recommendations["_meta"].update({
                    "llm_used": True,
                    "provider": (settings.llm_provider or "unknown"),
                    "fallback": False,
                })

                # Debug: log the final keys and counts
                logger.info(
                    f"Recommendations generated successfully: "
                    f"insights={len(recommendations.get('key_insights', []))}, "
                    f"actions={len(recommendations.get('action_plan', []))}, "
                    f"opportunities={len(recommendations.get('opportunities', []))}, "
                    f"risks={len(recommendations.get('risks_and_concerns', []))}"
                )

                # #region agent log
                log_event(
                    hypothesisId="H10",
                    runId="post-fix",
                    location="backend/app/agents/recommendation.py:generate_recommendations",
                    message="Recommendations JSON parsed successfully",
                    data={
                        "pid": __import__("os").getpid(),
                        "provider": settings.llm_provider,
                        "gemini_model": settings.gemini_model,
                        "top_keys": list(recommendations.keys())[:12],
                        "insight_count": len(recommendations.get("key_insights", [])),
                        "action_count": len(recommendations.get("action_plan", [])),
                        "opp_count": len(recommendations.get("opportunities", [])),
                        "risk_count": len(recommendations.get("risks_and_concerns", [])),
                    },
                )
                # #endregion

                return recommendations

            except json.JSONDecodeError as e:
                logger.warning(f"JSON parse error (attempt {attempt}/{max_attempts}): {e}")
                if attempt >= max_attempts:
                    logger.error(f"JSON parse failed after {max_attempts} attempts. Raw content: {last_content[:500]}")
                    return self._parse_free_text_recommendations(last_content)
                # Retry with a stronger prompt
                prompt += "\n\nYOUR PREVIOUS RESPONSE WAS INVALID JSON. Return ONLY a raw JSON object. No markdown. No code fences. No text before or after the JSON."
                continue

            except Exception as e:
                logger.error(f"Recommendation generation error: {e}")
                # #region agent log
                log_event(
                    hypothesisId="H3",
                    runId="pre-fix",
                    location="backend/app/agents/recommendation.py:generate_recommendations",
                    message="LLM call failed; falling back",
                    data={
                        "provider": settings.llm_provider,
                        "gemini_model": settings.gemini_model,
                        "classified": _classify_llm_error(e),
                        "err": str(e)[:500],
                    },
                )
                # #endregion
                return self._fallback_recommendations(analysis, reason=_classify_llm_error(e))

        # Should never reach here
        return self._fallback_recommendations(analysis, reason="exhausted_retries")

    def _validate_and_normalize(self, data: Dict) -> Dict:
        """
        Ensure the LLM response has all required keys and normalize
        different key naming conventions.
        """
        # Normalize key aliases (LLMs sometimes use different names)
        if "strategic_summary" in data and "executive_summary" not in data:
            data["executive_summary"] = data.pop("strategic_summary")

        if "risk_factors" in data and "risks_and_concerns" not in data:
            data["risks_and_concerns"] = data.pop("risk_factors")

        if "recommendations" in data and "action_plan" not in data:
            # Convert old-style recommendations to action_plan
            recs = data.pop("recommendations")
            if isinstance(recs, list):
                data["action_plan"] = [
                    {
                        "step": str(i + 1),
                        "action": r.get("action", r) if isinstance(r, dict) else str(r),
                        "expected_outcome": r.get("expected_impact", r.get("rationale", "")) if isinstance(r, dict) else "",
                    }
                    for i, r in enumerate(recs)
                ]

        # Ensure all required keys exist
        data.setdefault("executive_summary", "Analysis complete.")
        data.setdefault("key_insights", [])
        data.setdefault("action_plan", [])
        data.setdefault("opportunities", [])
        data.setdefault("risks_and_concerns", [])
        data.setdefault("next_steps", [])

        # Normalize items: if key_insights contains plain strings, wrap them
        data["key_insights"] = [
            item if isinstance(item, dict) else {"title": "Insight", "description": str(item), "impact": "Medium"}
            for item in data["key_insights"]
        ]

        data["action_plan"] = [
            item if isinstance(item, dict) else {"step": str(i + 1), "action": str(item), "expected_outcome": ""}
            for i, item in enumerate(data["action_plan"])
        ]

        data["opportunities"] = [
            item if isinstance(item, dict) else {"area": "General", "description": str(item), "potential_impact": "Medium"}
            for item in data["opportunities"]
        ]

        data["risks_and_concerns"] = [
            item if isinstance(item, dict) else {"risk": "Risk", "description": str(item), "severity": "Medium"}
            for item in data["risks_and_concerns"]
        ]

        return data

    def answer_business_query(
        self,
        query: str,
        analysis: Dict[str, Any],
        context_chunks: Optional[List[str]] = None,
        filename: str = "data",
    ) -> Optional[str]:
        """
        Answer a specific business question using analysis + optional RAG context.
        Returns None if LLM is unavailable to allow fallback to rule-based agent.
        """
        logger.info(f"RecommendationAgent: Answering query: '{query[:80]}'")

        try:
            llm = get_llm(temperature=0.3)
        except Exception as e:
            logger.error(f"LLM error during initialization: {e}")
            return None

        analysis_summary = self._build_analysis_summary(analysis, filename)

        context_section = ""
        if context_chunks:
            context_section = f"\n\nRelevant document excerpts:\n" + "\n---\n".join(context_chunks[:3])

        prompt = f"""You are analyzing the file: {filename}

Dataset Analysis:
{analysis_summary}
{context_section}

User Question: {query}

Provide a clear, data-driven answer."""

        try:
            messages = [
                SystemMessage(content=QUERY_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            response = invoke_llm(llm, messages)
            return _normalize_llm_content(getattr(response, "content", "")).strip()
        except Exception as e:
            logger.error(f"Query answering error: {e}")
            return None

    def answer_document_query(
        self,
        query: str,
        context_chunks: List[Dict],
        filename: str,
    ) -> str:
        """
        Answer a query from retrieved document chunks (RAG).
        """
        if not context_chunks:
            return "I couldn't find relevant information in the document to answer this question."

        try:
            llm = get_llm(temperature=0.3)
        except Exception as e:
            logger.error(f"LLM error: {e}")
            top_chunks = "\n\n".join([c["content"] for c in context_chunks[:3]])
            return f"Based on the document:\n\n{top_chunks[:1000]}"

        context_text = "\n\n---\n\n".join([
            f"[Excerpt {i+1} - relevance: {chunk['similarity']:.0%}]\n{chunk['content']}"
            for i, chunk in enumerate(context_chunks[:5])
        ])

        prompt = f"""Document: {filename}

Relevant excerpts from the document:
{context_text}

User Question: {query}

Answer based strictly on the document content above. If the answer isn't in the excerpts, say so clearly."""

        try:
            messages = [
                SystemMessage(content="""You are a business document analyst. 
Answer questions based only on the provided document excerpts.
Be concise, clear, and accurate. Use markdown formatting for readability.
Always cite relevant information from the document in your answer."""),
                HumanMessage(content=prompt)
            ]
            response = invoke_llm(llm, messages)
            return _normalize_llm_content(getattr(response, "content", "")).strip()
        except Exception as e:
            logger.error(f"Document query error: {e}")
            return "\n\n".join([chunk["content"][:300] for chunk in context_chunks[:2]])

    # ─── Helper Methods ────────────────────────────────────────────────────────

    def _build_analysis_summary(self, analysis: Dict, filename: str) -> str:
        """Convert analysis dict to a comprehensive text summary for LLM prompting."""
        parts = [f"File: {filename}"]

        overview = analysis.get("overview", {})
        if overview:
            parts.append(
                f"Dataset: {overview.get('total_rows', 'N/A')} rows × "
                f"{overview.get('total_columns', 'N/A')} columns"
            )
            num_cols = overview.get('numeric_columns', [])
            cat_cols = overview.get('categorical_columns', [])
            if num_cols:
                parts.append(f"Numeric Columns: {', '.join(num_cols[:10])}")
            if cat_cols:
                parts.append(f"Categorical Columns: {', '.join(cat_cols[:10])}")
            if overview.get('duplicate_rows', 0) > 0:
                parts.append(f"Duplicate Rows: {overview['duplicate_rows']}")

        mv = analysis.get("missing_values", {})
        if mv:
            parts.append(f"Missing data: {mv.get('total_missing_percentage', 0):.1f}% overall")
            cols_missing = mv.get("columns_with_missing", {})
            if cols_missing:
                missing_details = ", ".join([
                    f"{col} ({info['percentage']}%)" for col, info in list(cols_missing.items())[:5]
                ])
                parts.append(f"Columns with missing data: {missing_details}")

        stats = analysis.get("statistics", {})
        if stats:
            stat_lines = []
            for col, s in list(stats.items())[:8]:
                stat_lines.append(
                    f"  {col}: mean={s.get('mean', 'N/A')}, "
                    f"min={s.get('min', 'N/A')}, max={s.get('max', 'N/A')}, "
                    f"std={s.get('std', 'N/A')}, sum={s.get('sum', 'N/A')}, "
                    f"skewness={s.get('skewness', 'N/A')}"
                )
            parts.append("Key Statistics:\n" + "\n".join(stat_lines))

        corr = analysis.get("correlations", {}).get("strong_correlations", [])
        if corr:
            top5 = corr[:5]
            corr_text = "\n  ".join(
                [f"{c['column_1']} ↔ {c['column_2']}: r={c['correlation']} ({c['strength']})" for c in top5]
            )
            parts.append(f"Strong Correlations:\n  {corr_text}")

        trends = analysis.get("trends", {})
        if trends:
            trend_lines = []
            for col, info in list(trends.items())[:5]:
                trend_lines.append(
                    f"  {col}: {info['direction']} trend ({info.get('pct_change', 0):+.1f}%)"
                )
            parts.append("Trends:\n" + "\n".join(trend_lines))

        anomalies = analysis.get("anomalies", {})
        if anomalies:
            anom_lines = []
            for col, info in list(anomalies.items())[:5]:
                anom_lines.append(
                    f"  {col}: {info['outlier_count']} outliers ({info['outlier_percentage']}%)"
                )
            parts.append("Anomalies Detected:\n" + "\n".join(anom_lines))

        top_cats = analysis.get("top_categories", {})
        if top_cats:
            for col, counts in list(top_cats.items())[:3]:
                top_vals = list(counts.items())[:5]
                parts.append(f"Top {col}: " + ", ".join([f"{k} ({v})" for k, v in top_vals]))

        return "\n".join(parts)

    def _fallback_recommendations(self, analysis: Dict, reason: str = "llm_unavailable") -> Dict:
        """Comprehensive fallback recommendations when LLM is unavailable."""
        overview = analysis.get("overview", {})
        stats = analysis.get("statistics", {})
        trends = analysis.get("trends", {})
        anomalies = analysis.get("anomalies", {})
        missing = analysis.get("missing_values", {})

        # Build detailed fallback insights from available data
        insights = []

        if overview:
            insights.append({
                "title": "Dataset Overview",
                "description": (
                    f"The dataset contains {overview.get('total_rows', 'N/A')} records "
                    f"across {overview.get('total_columns', 'N/A')} columns. "
                    f"There are {len(overview.get('numeric_columns', []))} numeric columns "
                    f"and {len(overview.get('categorical_columns', []))} categorical columns."
                ),
                "impact": "Medium",
            })

        missing_pct = missing.get("total_missing_percentage", 0)
        if missing_pct > 0:
            insights.append({
                "title": "Data Quality Assessment",
                "description": f"Data completeness is {100 - missing_pct:.1f}%. Missing values detected at {missing_pct:.1f}% of total cells. This may affect analysis reliability for affected columns.",
                "impact": "High" if missing_pct > 10 else "Medium",
            })

        for col, trend in list(trends.items())[:3]:
            direction = trend.get("direction", "stable")
            pct = trend.get("pct_change", 0)
            insights.append({
                "title": f"{col} Trend Analysis",
                "description": f"{col} shows a {direction} trend with {pct:+.1f}% change over the observed period.",
                "impact": "High" if abs(pct) > 20 else "Medium",
            })

        for col, anom in list(anomalies.items())[:2]:
            insights.append({
                "title": f"Anomalies in {col}",
                "description": f"{anom['outlier_count']} outlier values detected ({anom['outlier_percentage']}% of data). Values outside [{anom.get('lower_bound', 'N/A')}, {anom.get('upper_bound', 'N/A')}] range.",
                "impact": "Medium",
            })

        # Ensure minimum items
        while len(insights) < 3:
            insights.append({
                "title": "Configure AI for Deeper Analysis",
                "description": "Add your LLM API key to enable AI-powered strategic recommendations. The system can generate executive-level insights when connected to an AI provider.",
                "impact": "High",
            })

        return {
            "executive_summary": (
                f"Automated statistical analysis complete for a dataset with "
                f"{overview.get('total_rows', 'N/A')} records and "
                f"{overview.get('total_columns', 'N/A')} columns. "
                f"Configure your LLM API key for AI-powered strategic insights."
            ),
            "key_insights": insights,
            "action_plan": [
                {"step": "1", "action": "Configure your LLM API key (GEMINI_API_KEY or OPENAI_API_KEY) in backend/.env", "expected_outcome": "Full AI-powered business intelligence"},
                {"step": "2", "action": "Restart the backend server after adding the key", "expected_outcome": "LLM connection established"},
                {"step": "3", "action": "Re-upload or re-analyze the dataset", "expected_outcome": "Detailed, actionable AI insights generated"},
            ],
            "opportunities": [
                {"area": "AI Integration", "description": "Enable full AI analysis for deep business intelligence", "potential_impact": "Unlock detailed strategic recommendations"},
            ],
            "risks_and_concerns": [
                {"risk": "Limited Insights", "description": "Without AI, only basic statistical analysis is available", "severity": "High"},
            ],
            "_meta": {
                "llm_used": False,
                "fallback": True,
                "fallback_reason": reason,
            },
        }

    def _fallback_query_answer(self, query: str, analysis: Dict) -> str:
        """Simple rule-based fallback when LLM is unavailable."""
        overview = analysis.get("overview", {})
        return (
            f"**Automated Analysis Results:**\n\n"
            f"Dataset: {overview.get('total_rows', 'N/A')} rows × {overview.get('total_columns', 'N/A')} columns.\n\n"
            f"⚠️ **AI-Powered Insights Unavailable:** To get a deep, strategic answer to your question ('{query}'), "
            f"please configure an LLM API key in the `backend/.env` file.\n\n"
            f"**How to fix:**\n"
            f"1. Open `backend/.env` (I've created it for you from the template).\n"
            f"2. Add your `GEMINI_API_KEY` or `OPENAI_API_KEY`.\n"
            f"3. Restart the backend server."
        )

    def _parse_free_text_recommendations(self, text: str) -> Dict:
        """Parse free-text LLM response when JSON parsing fails."""
        lines = [l.strip("- •*").strip() for l in text.split("\n") if l.strip()]

        return {
            "executive_summary": text[:500] if text else "Analysis complete. AI response could not be fully parsed.",
            "key_insights": [
                {"title": f"Insight {i+1}", "description": line, "impact": "Medium"}
                for i, line in enumerate(lines[:5]) if line
            ],
            "action_plan": [],
            "opportunities": [],
            "risks_and_concerns": [],
            "_meta": {
                "llm_used": True,
                "fallback": True,
                "fallback_reason": "invalid_llm_json",
            },
        }


# ─── Module-level helpers ──────────────────────────────────────────────────

def _classify_llm_error(e: Exception) -> str:
    msg = str(e).lower()
    if "api_key is not set" in msg or "not set in .env" in msg:
        return "missing_api_key"
    if "429" in msg or "rate limit" in msg or "resource_exhausted" in msg or "quota" in msg or "too many requests" in msg:
        return "rate_limited"
    if "timeout" in msg:
        return "timeout"
    if "403" in msg or "permission" in msg:
        return "permission_denied"
    if "404" in msg or "not found" in msg:
        return "model_not_found"
    return "llm_error"


def _strip_code_fences(text: str) -> str:
    """Remove markdown code fences wrapping JSON."""
    text = text.strip()
    # Remove ```json ... ``` or ``` ... ```
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first line (```json or ```)
        lines = lines[1:]
        # Remove last line if it's ```
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _normalize_llm_content(content: Any) -> str:
    """
    LangChain message.content can be a string OR a list of parts depending on provider/version.
    Normalize to plain text safely.
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if item is None:
                continue
            if isinstance(item, str):
                parts.append(item)
                continue
            if isinstance(item, dict):
                # Common shapes: {"type":"text","text":"..."} or {"text":"..."}
                txt = item.get("text") if isinstance(item.get("text"), str) else None
                if txt:
                    parts.append(txt)
                else:
                    parts.append(json.dumps(item, ensure_ascii=False)[:500])
                continue
            parts.append(str(item))
        return "\n".join([p for p in parts if p]).strip()
    return str(content)
