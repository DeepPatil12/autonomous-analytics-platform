"""
Retrieval Agent (RAG System)
Handles document chunking, embedding generation, ChromaDB storage,
and semantic similarity retrieval for unstructured document queries.
"""

import logging
import uuid
from typing import List, Dict, Optional, Any
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.utils.embedding_utils import chunk_text, generate_session_collection_name

logger = logging.getLogger(__name__)


class RetrievalAgent:
    """
    Implements a RAG pipeline:
    1. Chunk document text
    2. Generate embeddings via OpenAI
    3. Store in ChromaDB
    4. Retrieve relevant chunks for user query
    """

    def __init__(self):
        self._chroma_client = None
        self._embedding_fn = None

    @property
    def chroma_client(self):
        if self._chroma_client is None:
            self._chroma_client = chromadb.PersistentClient(
                path=settings.chromadb_path,
                settings=ChromaSettings(anonymized_telemetry=False)
            )
        return self._chroma_client

    @property
    def embedding_fn(self):
        if self._embedding_fn is None:
            from app.utils.embedding_utils import get_embedding_function
            self._embedding_fn = get_embedding_function()
        return self._embedding_fn

    def ingest_document(
        self,
        text: str,
        session_id: str,
        filename: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> Dict[str, Any]:
        """
        Process and store a document in ChromaDB.
        Returns metadata about the ingestion.
        """
        logger.info(f"RetrievalAgent: Ingesting document '{filename}' for session {session_id}")

        if not text.strip():
            raise ValueError("Empty document text — nothing to index.")

        # Split into chunks
        chunks = chunk_text(text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        logger.info(f"Split into {len(chunks)} chunks")

        if not chunks:
            raise ValueError("Text chunking produced no chunks.")

        # Get or create collection for this session
        collection_name = generate_session_collection_name(session_id)
        try:
            self.chroma_client.delete_collection(collection_name)
        except Exception:
            pass

        collection = self.chroma_client.create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

        # Generate embeddings and store
        batch_size = 50
        total_stored = 0

        for i in range(0, len(chunks), batch_size):
            batch_chunks = chunks[i:i + batch_size]
            try:
                embeddings = self.embedding_fn.embed_documents(batch_chunks)
                ids = [f"chunk_{i+j}_{uuid.uuid4().hex[:8]}" for j in range(len(batch_chunks))]
                metadatas = [
                    {
                        "chunk_index": i + j,
                        "filename": filename,
                        "session_id": session_id,
                        "char_start": sum(len(c) for c in chunks[:i + j]),
                    }
                    for j in range(len(batch_chunks))
                ]

                collection.add(
                    embeddings=embeddings,
                    documents=batch_chunks,
                    ids=ids,
                    metadatas=metadatas,
                )
                total_stored += len(batch_chunks)
            except Exception as e:
                logger.error(f"Embedding/storage error for batch {i}: {e}")
                raise

        logger.info(f"Stored {total_stored} chunks in ChromaDB collection '{collection_name}'")

        return {
            "collection_name": collection_name,
            "total_chunks": len(chunks),
            "stored_chunks": total_stored,
            "filename": filename,
        }

    def retrieve(
        self,
        query: str,
        session_id: str,
        n_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search for query in the session's ChromaDB collection.
        Returns list of relevant document chunks with metadata.
        """
        collection_name = generate_session_collection_name(session_id)

        try:
            collection = self.chroma_client.get_collection(collection_name)
        except Exception:
            logger.warning(f"Collection not found for session {session_id}")
            return []

        try:
            query_embedding = self.embedding_fn.embed_query(query)
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=min(n_results, collection.count()),
                include=["documents", "metadatas", "distances"]
            )

            chunks = []
            if results and results.get("documents"):
                for doc, meta, dist in zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0]
                ):
                    similarity = 1.0 - dist  # cosine distance → similarity
                    chunks.append({
                        "content": doc,
                        "metadata": meta,
                        "similarity": round(float(similarity), 4),
                    })

            # Sort by similarity descending
            chunks.sort(key=lambda x: x["similarity"], reverse=True)
            logger.info(f"Retrieved {len(chunks)} chunks for query: '{query[:60]}...'")
            return chunks

        except Exception as e:
            logger.error(f"Retrieval error: {e}")
            return []

    def get_collection_info(self, session_id: str) -> Optional[Dict]:
        """Get metadata about an existing collection."""
        collection_name = generate_session_collection_name(session_id)
        try:
            collection = self.chroma_client.get_collection(collection_name)
            return {
                "collection_name": collection_name,
                "document_count": collection.count(),
            }
        except Exception:
            return None

    def delete_collection(self, session_id: str) -> bool:
        """Remove the document collection for a session."""
        collection_name = generate_session_collection_name(session_id)
        try:
            self.chroma_client.delete_collection(collection_name)
            return True
        except Exception:
            return False
