"""Vector retrieval using Qdrant."""

import json
import logging
from pathlib import Path
from typing import Optional

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
import numpy as np

logger = logging.getLogger(__name__)


class VectorRetriever:
    """Vector retrieval using Qdrant and SentenceTransformers."""

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        qdrant_url: str = "http://localhost:6333",
        collection_name: str = "docs"
    ):
        """Initialize vector retriever.

        Args:
            model_name: SentenceTransformer model name
            qdrant_url: URL to Qdrant server
            collection_name: Qdrant collection name
        """
        self.model_name = model_name
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name

        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()

        logger.info(f"Connecting to Qdrant at {qdrant_url}")
        self.client = QdrantClient(url=qdrant_url)

        self.point_id_counter = 0

    def create_collection(self) -> None:
        """Create Qdrant collection for document vectors."""
        try:
            # Check if collection exists
            collections = self.client.get_collections()
            existing_names = [c.name for c in collections.collections]

            if self.collection_name in existing_names:
                logger.info(f"Collection '{self.collection_name}' already exists")
                return

            # Create new collection
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.embedding_dim,
                    distance=Distance.COSINE
                ),
            )
            logger.info(f"Created collection '{self.collection_name}'")

        except Exception as e:
            logger.error(f"Failed to create collection: {e}")
            raise

    def index_chunks(self, chunks_file: Path, batch_size: int = 32) -> None:
        """Index chunks from JSONL file into Qdrant.

        Args:
            chunks_file: Path to JSONL file with chunks
            batch_size: Batch size for embedding generation
        """
        logger.info(f"Indexing chunks from {chunks_file}")

        self.create_collection()

        chunks = []
        embeddings_batch = []
        texts_batch = []
        point_id = 0

        with open(chunks_file, "r") as f:
            for line_num, line in enumerate(f, 1):
                if not line.strip():
                    continue

                try:
                    chunk = json.loads(line)
                    chunks.append(chunk)
                    texts_batch.append(chunk["text"])

                    # Process batch when size reached
                    if len(texts_batch) >= batch_size or line_num == sum(1 for _ in open(chunks_file)):
                        embeddings = self.model.encode(texts_batch)
                        embeddings_batch.extend(embeddings)

                        # Create points and upsert
                        if len(chunks) >= batch_size or line_num == sum(1 for _ in open(chunks_file)):
                            self._upsert_points(chunks, embeddings_batch, point_id)
                            point_id += len(chunks)
                            chunks = []
                            embeddings_batch = []
                            texts_batch = []

                except Exception as e:
                    logger.warning(f"Failed to process line {line_num}: {e}")

        logger.info(f"Indexed {point_id} documents into Qdrant")

    def _upsert_points(self, chunks: list[dict], embeddings: list, start_id: int) -> None:
        """Upsert points to Qdrant.

        Args:
            chunks: List of chunk dictionaries
            embeddings: List of embedding vectors
            start_id: Starting point ID
        """
        points = []

        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = start_id + i

            payload = {
                "text": chunk["text"],
                "source": chunk["source"],
                "url": chunk["url"],
                "framework": chunk["framework"],
                "section": chunk["section"],
                "metadata": chunk["metadata"],
            }

            point = PointStruct(
                id=point_id,
                vector=embedding.tolist() if isinstance(embedding, np.ndarray) else embedding,
                payload=payload,
            )
            points.append(point)

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

    def search(
        self,
        query: str,
        framework: Optional[str] = None,
        top_k: int = 10
    ) -> list[dict]:
        """Search for similar documents.

        Args:
            query: Search query
            framework: Optional framework filter
            top_k: Number of results to return

        Returns:
            List of search results with scores
        """
        try:
            # Generate query embedding
            query_embedding = self.model.encode(query)

            # Create filter if framework specified
            filters = None
            if framework:
                filters = Filter(
                    must=[
                        FieldCondition(
                            key="framework",
                            match=MatchValue(value=framework)
                        )
                    ]
                )

            # Search
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding.tolist() if isinstance(query_embedding, np.ndarray) else query_embedding,
                query_filter=filters,
                limit=top_k,
            )

            # Format results
            results = []
            for result in search_results:
                results.append({
                    "doc_id": result.id,
                    "text": result.payload["text"],
                    "source": result.payload["source"],
                    "url": result.payload["url"],
                    "framework": result.payload["framework"],
                    "section": result.payload["section"],
                    "score": float(result.score),
                    "metadata": result.payload["metadata"],
                })

            return results

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    def delete_collection(self) -> None:
        """Delete collection from Qdrant."""
        try:
            self.client.delete_collection(collection_name=self.collection_name)
            logger.info(f"Deleted collection '{self.collection_name}'")
        except Exception as e:
            logger.warning(f"Failed to delete collection: {e}")

    def get_collection_stats(self) -> dict:
        """Get collection statistics.

        Returns:
            Dictionary with collection stats
        """
        try:
            collection_info = self.client.get_collection(self.collection_name)
            return {
                "collection_name": self.collection_name,
                "point_count": collection_info.points_count,
                "vector_size": self.embedding_dim,
                "distance_metric": "COSINE",
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {}
