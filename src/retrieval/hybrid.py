"""Hybrid retrieval combining BM25 and vector search."""

import logging
from typing import Optional
from collections import defaultdict

from src.retrieval.bm25 import BM25Retriever
from src.retrieval.vector import VectorRetriever

logger = logging.getLogger(__name__)


class HybridRetriever:
    """Hybrid retrieval combining BM25 and vector search."""

    def __init__(
        self,
        bm25_weight: float = 0.3,
        vector_weight: float = 0.7,
        bm25_index_dir: str = "data/bm25_index",
        model_name: str = "all-MiniLM-L6-v2",
        qdrant_url: str = "http://localhost:6333",
    ):
        """Initialize hybrid retriever.

        Args:
            bm25_weight: Weight for BM25 results
            vector_weight: Weight for vector search results
            bm25_index_dir: Directory for BM25 index
            model_name: SentenceTransformer model name
            qdrant_url: URL to Qdrant server
        """
        self.bm25_weight = bm25_weight
        self.vector_weight = vector_weight

        logger.info("Initializing BM25 retriever")
        self.bm25 = BM25Retriever(index_dir=bm25_index_dir)

        logger.info("Initializing Vector retriever")
        self.vector = VectorRetriever(
            model_name=model_name,
            qdrant_url=qdrant_url
        )

    def build_index(self, chunks_file: str) -> None:
        """Build both BM25 and vector indexes.

        Args:
            chunks_file: Path to JSONL file with chunks
        """
        logger.info("Building hybrid indexes")

        from pathlib import Path
        chunks_path = Path(chunks_file)

        # Build BM25 index
        logger.info("Building BM25 index...")
        self.bm25.build_index(chunks_path)

        # Build vector index
        logger.info("Building vector index...")
        self.vector.create_collection()
        self.vector.index_chunks(chunks_path)

        logger.info("Hybrid indexes built successfully")

    def search(
        self,
        query: str,
        framework: Optional[str] = None,
        top_k: int = 10,
        use_bm25: bool = True,
        use_vector: bool = True,
    ) -> list[dict]:
        """Hybrid search combining BM25 and vector results.

        Args:
            query: Search query
            framework: Optional framework filter
            top_k: Number of results to return
            use_bm25: Include BM25 results
            use_vector: Include vector search results

        Returns:
            List of ranked results
        """
        logger.debug(f"Hybrid search: '{query}'")

        results_by_doc = defaultdict(lambda: {"score": 0, "data": None})

        # BM25 search
        if use_bm25:
            logger.debug("Running BM25 search...")
            try:
                bm25_results = self.bm25.search(query, framework=framework, top_k=top_k * 2)

                # Normalize and combine scores
                max_bm25_score = max([r["score"] for r in bm25_results], default=1)
                for i, result in enumerate(bm25_results):
                    normalized_score = (result["score"] / max_bm25_score) if max_bm25_score > 0 else 0
                    rank_score = (top_k * 2 - i) / (top_k * 2)  # Position-based boost
                    combined = normalized_score * 0.5 + rank_score * 0.5

                    doc_key = f"{result['framework']}_{result['doc_id']}"
                    results_by_doc[doc_key]["score"] += combined * self.bm25_weight
                    if results_by_doc[doc_key]["data"] is None:
                        results_by_doc[doc_key]["data"] = result
                    results_by_doc[doc_key]["data"]["bm25_score"] = result["score"]

            except Exception as e:
                logger.warning(f"BM25 search failed: {e}")

        # Vector search
        if use_vector:
            logger.debug("Running vector search...")
            try:
                vector_results = self.vector.search(query, framework=framework, top_k=top_k * 2)

                # Normalize and combine scores
                max_vector_score = max([r["score"] for r in vector_results], default=1)
                for i, result in enumerate(vector_results):
                    normalized_score = (result["score"] / max_vector_score) if max_vector_score > 0 else 0
                    rank_score = (top_k * 2 - i) / (top_k * 2)
                    combined = normalized_score * 0.5 + rank_score * 0.5

                    doc_key = f"{result['framework']}_{result['doc_id']}"
                    results_by_doc[doc_key]["score"] += combined * self.vector_weight
                    if results_by_doc[doc_key]["data"] is None:
                        results_by_doc[doc_key]["data"] = result
                    results_by_doc[doc_key]["data"]["vector_score"] = result["score"]

            except Exception as e:
                logger.warning(f"Vector search failed: {e}")

        # Rank and return top results
        ranked_results = sorted(
            [{"hybrid_score": v["score"], **v["data"]} for v in results_by_doc.values()],
            key=lambda x: x["hybrid_score"],
            reverse=True
        )[:top_k]

        logger.debug(f"Returning {len(ranked_results)} results")
        return ranked_results

    def get_stats(self) -> dict:
        """Get retrieval system statistics.

        Returns:
            Dictionary with stats
        """
        return {
            "bm25_weight": self.bm25_weight,
            "vector_weight": self.vector_weight,
            "vector_collection": self.vector.get_collection_stats(),
        }
