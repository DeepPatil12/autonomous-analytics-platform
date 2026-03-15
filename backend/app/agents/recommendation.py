"""
Recommendation Agent
Uses an LLM to generate actionable business insights and recommendations
based on the structured analysis output from the Data Analyst Agent.
"""

import json
import logging
from typing import Any, Dict, List, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage

from app.utils.embedding_utils import get_llm

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert business intelligence analyst and strategic advisor.
Your role is to interpret data analysis results and provide clear, actionable business insights.

Guidelines:
- Be specific and data-driven — cite actual numbers from the analysis
- Structure your response clearly with sections
- Focus on actionable recommendations a business manager can implement
- Identify both opportunities and risks
- Keep language professional but accessible to non-technical stakeholders
- Do NOT mention technical terms like "DataFrame", "correlation coefficient", "p-value"
- Use business-friendly language throughout

Always format your response as JSON with this exact structure:
{
  "executive_summary": "2-3 sentence overview of the key finding",
  "key_insights": [
    "Insight 1 with specific numbers",
    "Insight 2 with specific numbers",
    "Insight 3 with specific numbers"
  ],
  "opportunities": [
    "Opportunity 1",
    "Opportunity 2"
  ],
  "risks_and_concerns": [
    "Risk 1",
    "Risk 2"
  ],
  "recommendations": [
    {
      "priority": "HIGH|MEDIUM|LOW",
      "action": "Specific action to take",
      "rationale": "Why this is recommended based on the data",
      "expected_impact": "What outcome to expect"
    }
  ],
  "next_steps": [
    "Immediate action 1",
    "Immediate action 2"
  ]
}"""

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

        try:
            llm = get_llm(temperature=0.4)
        except Exception as e:
            logger.error(f"LLM initialization failed: {e}")
            return self._fallback_recommendations(analysis)

        analysis_summary = self._build_analysis_summary(analysis, filename)

        prompt = f"""Analyze the following business dataset analysis and provide strategic recommendations.

Dataset: {filename}

Analysis Results:
{analysis_summary}

{f"User's specific question: {user_query}" if user_query else "Provide a comprehensive analysis."}

Respond with the JSON structure specified in your instructions."""

        try:
            messages = [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            response = llm.invoke(messages)
            content = response.content.strip()

            # Strip markdown code fences if present
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1])

            recommendations = json.loads(content)
            return recommendations

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error in recommendations: {e}")
            return self._parse_free_text_recommendations(content if 'content' in dir() else "")
        except Exception as e:
            logger.error(f"Recommendation generation error: {e}")
            return self._fallback_recommendations(analysis)

    def answer_business_query(
        self,
        query: str,
        analysis: Dict[str, Any],
        context_chunks: Optional[List[str]] = None,
        filename: str = "data",
    ) -> str:
        """
        Answer a specific business question using analysis + optional RAG context.
        """
        logger.info(f"RecommendationAgent: Answering query: '{query[:80]}'")

        try:
            llm = get_llm(temperature=0.3)
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return self._fallback_query_answer(query, analysis)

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
            response = llm.invoke(messages)
            return response.content.strip()
        except Exception as e:
            logger.error(f"Query answering error: {e}")
            return self._fallback_query_answer(query, analysis)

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
            response = llm.invoke(messages)
            return response.content.strip()
        except Exception as e:
            logger.error(f"Document query error: {e}")
            return "\n\n".join([chunk["content"][:300] for chunk in context_chunks[:2]])

    # ─── Helper Methods ────────────────────────────────────────────────────────

    def _build_analysis_summary(self, analysis: Dict, filename: str) -> str:
        """Convert analysis dict to a readable text summary for LLM prompting."""
        parts = [f"File: {filename}"]

        overview = analysis.get("overview", {})
        if overview:
            parts.append(
                f"Dataset: {overview.get('total_rows', 'N/A')} rows × "
                f"{overview.get('total_columns', 'N/A')} columns"
            )
            parts.append(f"Columns: {', '.join(overview.get('numeric_columns', [])[:6])}")

        mv = analysis.get("missing_values", {})
        if mv:
            parts.append(f"Missing data: {mv.get('total_missing_percentage', 0):.1f}%")

        stats = analysis.get("statistics", {})
        if stats:
            stat_lines = []
            for col, s in list(stats.items())[:5]:
                stat_lines.append(
                    f"  {col}: mean={s.get('mean', 'N/A')}, "
                    f"min={s.get('min', 'N/A')}, max={s.get('max', 'N/A')}, "
                    f"sum={s.get('sum', 'N/A')}"
                )
            parts.append("Statistics:\n" + "\n".join(stat_lines))

        corr = analysis.get("correlations", {}).get("strong_correlations", [])
        if corr:
            top3 = corr[:3]
            corr_text = ", ".join(
                [f"{c['column_1']}↔{c['column_2']} ({c['correlation']})" for c in top3]
            )
            parts.append(f"Strong correlations: {corr_text}")

        trends = analysis.get("trends", {})
        if trends:
            trend_text = ", ".join(
                [f"{col}: {info['direction']} ({info.get('pct_change', 0):+.1f}%)"
                 for col, info in list(trends.items())[:3]]
            )
            parts.append(f"Trends: {trend_text}")

        anomalies = analysis.get("anomalies", {})
        if anomalies:
            anom_text = ", ".join(
                [f"{col}: {info['outlier_count']} outliers" for col, info in list(anomalies.items())[:3]]
            )
            parts.append(f"Anomalies detected: {anom_text}")

        top_cats = analysis.get("top_categories", {})
        if top_cats:
            for col, counts in list(top_cats.items())[:2]:
                top_vals = list(counts.items())[:3]
                parts.append(f"Top {col}: " + ", ".join([f"{k}={v}" for k, v in top_vals]))

        return "\n".join(parts)

    def _fallback_recommendations(self, analysis: Dict) -> Dict:
        """Minimal recommendations when LLM is unavailable."""
        overview = analysis.get("overview", {})
        stats = analysis.get("statistics", {})
        trends = analysis.get("trends", {})

        insights = []
        if overview:
            insights.append(
                f"Dataset contains {overview.get('total_rows', 'N/A')} records "
                f"across {overview.get('total_columns', 'N/A')} columns."
            )

        missing_pct = analysis.get("missing_values", {}).get("total_missing_percentage", 0)
        if missing_pct > 10:
            insights.append(f"Data quality concern: {missing_pct:.1f}% of values are missing.")

        for col, trend in list(trends.items())[:2]:
            direction = trend.get("direction", "stable")
            pct = trend.get("pct_change", 0)
            insights.append(f"{col} shows {direction} trend ({pct:+.1f}% change).")

        return {
            "executive_summary": "Automated analysis complete. Configure LLM API key for AI-powered insights.",
            "key_insights": insights or ["Analysis complete — see charts for visual breakdown."],
            "opportunities": ["Review high-performing segments", "Investigate upward trends"],
            "risks_and_concerns": ["Address missing data", "Monitor declining metrics"],
            "recommendations": [
                {
                    "priority": "HIGH",
                    "action": "Configure OpenAI API key for AI-powered recommendations",
                    "rationale": "Enable full LLM-powered business intelligence",
                    "expected_impact": "Detailed, actionable insights from your data"
                }
            ],
            "next_steps": ["Add OPENAI_API_KEY to .env file", "Re-run analysis for AI recommendations"]
        }

    def _fallback_query_answer(self, query: str, analysis: Dict) -> str:
        """Simple rule-based fallback when LLM is unavailable."""
        overview = analysis.get("overview", {})
        return (
            f"**Analysis Result:**\n\n"
            f"Dataset: {overview.get('total_rows', 'N/A')} rows × "
            f"{overview.get('total_columns', 'N/A')} columns\n\n"
            f"To get AI-powered answers to '{query}', please configure your "
            f"OpenAI API key in the `.env` file."
        )

    def _parse_free_text_recommendations(self, text: str) -> Dict:
        """Parse free-text LLM response when JSON parsing fails."""
        return {
            "executive_summary": text[:300] if text else "Analysis complete.",
            "key_insights": [line.strip("- •*") for line in text.split("\n") if line.strip()][:5],
            "opportunities": [],
            "risks_and_concerns": [],
            "recommendations": [],
            "next_steps": []
        }
