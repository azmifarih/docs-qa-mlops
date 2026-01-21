"""BM25 sparse retrieval using Whoosh."""

import json
import logging
from pathlib import Path
from typing import Optional

from whoosh.index import open_dir, create_in
from whoosh.fields import Schema, TEXT, ID, KEYWORD, STORED
from whoosh.qparser import QueryParser
from whoosh.analysis import StemmingAnalyzer

logger = logging.getLogger(__name__)


class BM25Retriever:
    """BM25 retrieval using Whoosh."""

    def __init__(self, index_dir: str = "data/bm25_index"):
        """Initialize BM25 retriever.

        Args:
            index_dir: Directory for BM25 index
        """
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.index = None
        self.schema = self._create_schema()

    def _create_schema(self):
        """Create Whoosh schema for documents."""
        return Schema(
            doc_id=ID(stored=True, unique=True),
            text=TEXT(stored=True, analyzer=StemmingAnalyzer()),
            source=KEYWORD(stored=True),
            url=ID(stored=True),
            framework=KEYWORD(stored=True),
            section=TEXT(stored=True),
            metadata=STORED,
        )

    def build_index(self, chunks_file: Path) -> None:
        """Build BM25 index from chunks JSONL file.

        Args:
            chunks_file: Path to JSONL file with chunks
        """
        logger.info(f"Building BM25 index from {chunks_file}")

        # Create new index
        self.index = create_in(str(self.index_dir), self.schema)
        writer = self.index.writer()

        doc_count = 0
        with open(chunks_file, "r") as f:
            for line_num, line in enumerate(f, 1):
                if not line.strip():
                    continue

                try:
                    chunk = json.loads(line)
                    doc_id = f"{chunk['framework']}_{chunk['source']}_{chunk['chunk_id']}"

                    writer.add_document(
                        doc_id=doc_id,
                        text=chunk["text"],
                        source=chunk["source"],
                        url=chunk["url"],
                        framework=chunk["framework"],
                        section=chunk["section"],
                        metadata=json.dumps(chunk["metadata"]),
                    )
                    doc_count += 1

                except Exception as e:
                    logger.warning(f"Failed to index line {line_num}: {e}")

        writer.commit()
        logger.info(f"Indexed {doc_count} documents")

    def search(self, query: str, framework: Optional[str] = None, top_k: int = 10) -> list[dict]:
        """Search using BM25.

        Args:
            query: Search query
            framework: Optional framework filter
            top_k: Number of results to return

        Returns:
            List of search results with scores
        """
        if self.index is None:
            self._load_index()

        if self.index is None:
            logger.warning("No BM25 index available")
            return []

        try:
            searcher = self.index.searcher()
            parser = QueryParser("text", self.index.schema)

            # Build query with optional framework filter
            if framework:
                query_str = f"text:({query}) AND framework:{framework}"
            else:
                query_str = f"text:({query})"

            parsed_query = parser.parse(query_str)
            results = searcher.search(parsed_query, limit=top_k)

            output = []
            for result in results:
                output.append({
                    "doc_id": result["doc_id"],
                    "text": result["text"],
                    "source": result["source"],
                    "url": result["url"],
                    "framework": result["framework"],
                    "section": result["section"],
                    "score": float(result.score),
                    "metadata": json.loads(result["metadata"]),
                })

            return output

        except Exception as e:
            logger.error(f"BM25 search failed: {e}")
            return []

    def _load_index(self) -> None:
        """Load existing BM25 index."""
        try:
            index_exists = (self.index_dir / "WRITELOCK").exists() or len(list(self.index_dir.glob("*.toc"))) > 0

            if index_exists:
                self.index = open_dir(str(self.index_dir))
                logger.info("Loaded existing BM25 index")
            else:
                logger.warning("No BM25 index found")
        except Exception as e:
            logger.error(f"Failed to load BM25 index: {e}")

    def delete_index(self) -> None:
        """Delete existing index."""
        import shutil

        if self.index_dir.exists():
            shutil.rmtree(self.index_dir)
            self.index = None
            logger.info("Deleted BM25 index")
