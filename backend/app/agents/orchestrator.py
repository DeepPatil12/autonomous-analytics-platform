"""
Orchestrator Agent
The central coordinator of the multi-agent system.
Detects intent, manages agent execution flow, and assembles final responses.
"""

import json
import logging
import uuid
from typing import Any, Dict, List, Optional
import pandas as pd

from app.agents.file_processor import FileProcessingAgent
from app.agents.data_analyst import DataAnalystAgent
from app.agents.retrieval_rag import RetrievalAgent
from app.agents.visualization import VisualizationAgent
from app.agents.recommendation import RecommendationAgent

logger = logging.getLogger(__name__)


class OrchestratorAgent:
    """
    Orchestrates the full analytics workflow:
    
    Upload flow:
      FileProcessor → DataAnalyst | RetrievalAgent → VisualizationAgent → RecommendationAgent
    
    Query flow:
      Intent Detection → DataAnalyst | RetrievalAgent → RecommendationAgent → Assemble Response
    """

    def __init__(self):
        self.file_processor = FileProcessingAgent()
        self.data_analyst = DataAnalystAgent()
        self.retrieval_agent = RetrievalAgent()
        self.visualization_agent = VisualizationAgent()
        self.recommendation_agent = RecommendationAgent()

        # In-memory session store (replace with Redis for production)
        self._sessions: Dict[str, Dict] = {}

    # ─── Upload Processing ────────────────────────────────────────────────────

    def process_upload(
        self,
        file_path: str,
        filename: str,
        session_id: str,
    ) -> Dict[str, Any]:
        """
        Full upload processing pipeline.
        Returns structured analysis results ready for storage and frontend display.
        """
        logger.info(f"Orchestrator: Processing upload '{filename}' for session {session_id}")

        # Step 1: File Processing
        file_category, content = self.file_processor.process(file_path, filename)

        analysis_id = f"analysis_{uuid.uuid4().hex[:12]}"
        result = {
            "analysis_id": analysis_id,
            "session_id": session_id,
            "file_name": filename,
            "file_type": file_category,
            "status": "success",
        }

        if file_category == "structured":
            # Steps 2-4: Data Analysis → Visualization → Recommendations
            df: pd.DataFrame = content
            schema = self.file_processor.get_schema_info(df)

            # Step 2: EDA
            analysis = self.data_analyst.analyze(df, filename)

            # Step 3: Visualization
            charts = self.visualization_agent.prepare_charts(analysis)

            # Step 4: Recommendations
            recommendations = self.recommendation_agent.generate_recommendations(
                analysis, filename
            )

            result.update({
                "schema": schema,
                "summary": analysis.get("overview", {}),
                "statistics": analysis.get("statistics", {}),
                "correlations": analysis.get("correlations", {}),
                "trends": analysis.get("trends", {}),
                "anomalies": analysis.get("anomalies", {}),
                "top_categories": analysis.get("top_categories", {}),
                "missing_values": analysis.get("missing_values", {}),
                "charts": charts,
                "recommendations": recommendations,
                "raw_analysis": analysis,
            })

            # Store session context
            self._sessions[session_id] = {
                "file_type": "structured",
                "filename": filename,
                "analysis_id": analysis_id,
                "analysis": analysis,
                "df_columns": list(df.columns),
                "df_sample": df.head(5).to_dict(orient="records"),
            }

        else:  # unstructured
            # Steps 2-3: Document Ingestion → Retrieval Setup
            text: str = content
            ingest_result = self.retrieval_agent.ingest_document(
                text, session_id, filename
            )

            result.update({
                "summary": {
                    "document_length": len(text),
                    "chunks_indexed": ingest_result["total_chunks"],
                    "filename": filename,
                },
                "charts": [],
                "recommendations": {
                    "executive_summary": "Document indexed successfully. Ask questions about the document content.",
                    "key_insights": [
                        f"Document '{filename}' has been processed and indexed.",
                        f"{ingest_result['stored_chunks']} text chunks stored for retrieval.",
                        "Use natural language questions to explore the document."
                    ],
                    "recommendations": [],
                    "opportunities": [],
                    "risks_and_concerns": [],
                    "next_steps": ["Ask a question about the document"]
                },
            })

            self._sessions[session_id] = {
                "file_type": "unstructured",
                "filename": filename,
                "analysis_id": analysis_id,
                "document_chunks": ingest_result["total_chunks"],
                "text_preview": text[:500],
                "text_char_count": len(text),
            }

        return result

    # ─── Query Processing ─────────────────────────────────────────────────────

    def process_query(
        self,
        query: str,
        session_id: str,
        chat_history: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        Process a natural language query using session context.
        Returns a structured response with answer, charts, and recommendations.
        """
        logger.info(f"Orchestrator: Processing query for session {session_id}: '{query[:80]}'")

        session = self._sessions.get(session_id)
        if not session:
            return {
                "answer": "⚠️ No file has been uploaded for this session. Please upload a file first.",
                "charts": [],
                "recommendations": None,
                "query_type": "error",
            }

        file_type = session.get("file_type")
        filename = session.get("filename", "your file")

        # ── Intent detection: PPT / Storyline ───────────────────────────
        q_lower = query.lower()
        if any(kw in q_lower for kw in ["ppt", "presentation", "slides", "powerpoint"]):
            return {
                "answer": "✅ Click the **Generate Presentation** button in the left panel to download your .pptx report with 10 slides.",
                "charts": [],
                "query_type": "ppt_redirect",
            }
        if any(kw in q_lower for kw in ["story", "storyline", "narrative", "explain data", "summarize insights"]):
            return {
                "answer": "✅ Click the **Story Outline** tab (or the 📖 Book icon) in the centre panel to see your AI-narrated business story.",
                "charts": [],
                "query_type": "storyline_redirect",
            }
        # ── End intent detection ─────────────────────────────────────────

        if file_type == "structured":
            return self._handle_structured_query(query, session, filename)
        elif file_type == "unstructured":
            return self._handle_document_query(query, session_id, filename)
        else:
            return {
                "answer": "Unable to process query — unknown file type in session.",
                "charts": [],
                "recommendations": None,
                "query_type": "error",
            }

    def _handle_structured_query(
        self, query: str, session: Dict, filename: str
    ) -> Dict[str, Any]:
        """Handle queries about structured/tabular data."""
        analysis = session.get("analysis", {})

        # First try simple rule-based answer (fast, no LLM)
        quick_answer = self.data_analyst.answer_query(
            pd.DataFrame(session.get("df_sample", [])),
            query,
            analysis
        )

        # Always get LLM answer for context-aware responses
        try:
            llm_answer = self.recommendation_agent.answer_business_query(
                query=query,
                analysis=analysis,
                filename=filename,
            )
        except Exception as e:
            logger.warning(f"Orchestrator: LLM query failed, using rule-based fallback. Error: {e}")
            llm_answer = None

        if llm_answer:
            answer = llm_answer
        elif quick_answer:
            logger.info("Orchestrator: Using rule-based quick answer.")
            answer = quick_answer
        else:
            # Final fallback if both fail
            logger.info("Orchestrator: Both LLM and rule-based failed, using generic fallback.")
            answer = self.recommendation_agent._fallback_query_answer(query, analysis)

        # Build query-specific charts if relevant
        query_charts = self._build_query_charts(query, analysis)

        return {
            "answer": answer,
            "charts": query_charts,
            "query_type": "structured",
            "filename": filename,
        }

    def _handle_document_query(
        self, query: str, session_id: str, filename: str
    ) -> Dict[str, Any]:
        """Handle queries about unstructured documents using RAG."""
        # Retrieve relevant chunks
        chunks = self.retrieval_agent.retrieve(
            query=query,
            session_id=session_id,
            n_results=5,
        )

        # Generate LLM answer from retrieved context
        answer = self.recommendation_agent.answer_document_query(
            query=query,
            context_chunks=chunks,
            filename=filename,
        )

        return {
            "answer": answer,
            "charts": [],
            "query_type": "document",
            "filename": filename,
            "sources": [
                {
                    "excerpt": chunk["content"][:200] + "...",
                    "similarity": chunk["similarity"],
                    "chunk_index": chunk["metadata"].get("chunk_index", 0),
                }
                for chunk in chunks[:3]
            ],
        }

    def _build_query_charts(self, query: str, analysis: Dict) -> List[Dict]:
        """Generate contextual charts based on query keywords."""
        query_lower = query.lower()
        charts = analysis.get("raw_charts", [])
        full_charts = analysis.get("charts", [])

        if "trend" in query_lower or "over time" in query_lower or "history" in query_lower:
            return [c for c in full_charts if c.get("type") == "line"]

        if "distribution" in query_lower or "spread" in query_lower or "histogram" in query_lower:
            return [c for c in full_charts if "Distribution" in c.get("title", "")]

        if "correlation" in query_lower or "relationship" in query_lower:
            return [c for c in full_charts if c.get("type") == "heatmap"]

        if "category" in query_lower or "compare" in query_lower or "breakdown" in query_lower:
            return [c for c in full_charts if c.get("type") == "bar"][:2]

        return []

    def get_session(self, session_id: str) -> Optional[Dict]:
        """Return session metadata."""
        return self._sessions.get(session_id)

    def clear_session(self, session_id: str) -> None:
        """Clear session data and vector store."""
        if session_id in self._sessions:
            del self._sessions[session_id]
        self.retrieval_agent.delete_collection(session_id)


# Singleton instance
orchestrator = OrchestratorAgent()
