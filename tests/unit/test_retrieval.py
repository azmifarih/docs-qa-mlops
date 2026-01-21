"""Tests for retrieval modules."""

import pytest
import json
from pathlib import Path

from src.retrieval.bm25 import BM25Retriever
from src.retrieval.hybrid import HybridRetriever


class TestBM25Retriever:
    """Test cases for BM25Retriever."""

    def test_initialization(self, temp_data_dir):
        """Test BM25 retriever initialization."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        assert retriever.index_dir == temp_data_dir / "bm25"
        assert retriever.schema is not None

    def test_build_index(self, temp_data_dir, sample_text):
        """Test building BM25 index."""
        # Create sample chunks file
        chunks_file = temp_data_dir / "test_chunks.jsonl"
        chunks = [
            {
                "text": sample_text,
                "source": "Test",
                "url": "http://test.com",
                "framework": "rust",
                "section": "Introduction",
                "chunk_id": 0,
                "metadata": {"key": "value"}
            }
        ]

        with open(chunks_file, "w") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk) + "\n")

        # Build index
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(chunks_file)

        assert retriever.index is not None

    def test_search_basic(self, temp_data_dir):
        """Test basic BM25 search."""
        chunks_file = temp_data_dir / "test_chunks.jsonl"
        chunks = [
            {
                "text": "Rust is a systems programming language",
                "source": "Rust Book",
                "url": "http://rust.com",
                "framework": "rust",
                "section": "Introduction",
                "chunk_id": 0,
                "metadata": {}
            },
            {
                "text": "Python is a high-level programming language",
                "source": "Python Docs",
                "url": "http://python.org",
                "framework": "python",
                "section": "Introduction",
                "chunk_id": 0,
                "metadata": {}
            }
        ]

        with open(chunks_file, "w") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk) + "\n")

        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(chunks_file)

        # Search
        results = retriever.search("Rust systems", top_k=5)

        assert len(results) > 0
        # Rust-related result should rank higher
        assert results[0]["framework"] == "rust"

    def test_search_with_framework_filter(self, temp_data_dir):
        """Test BM25 search with framework filter."""
        chunks_file = temp_data_dir / "test_chunks.jsonl"
        chunks = [
            {
                "text": "programming",
                "source": "Rust Book",
                "url": "http://rust.com",
                "framework": "rust",
                "section": "Intro",
                "chunk_id": 0,
                "metadata": {}
            },
            {
                "text": "programming",
                "source": "Python Docs",
                "url": "http://python.org",
                "framework": "python",
                "section": "Intro",
                "chunk_id": 0,
                "metadata": {}
            }
        ]

        with open(chunks_file, "w") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk) + "\n")

        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(chunks_file)

        # Search with filter
        results = retriever.search("programming", framework="python", top_k=5)

        assert len(results) > 0
        assert all(r["framework"] == "python" for r in results)

    def test_search_no_results(self, temp_data_dir):
        """Test BM25 search with no matching results."""
        chunks_file = temp_data_dir / "test_chunks.jsonl"
        chunks = [
            {
                "text": "Rust programming language",
                "source": "Test",
                "url": "http://test.com",
                "framework": "rust",
                "section": "Intro",
                "chunk_id": 0,
                "metadata": {}
            }
        ]

        with open(chunks_file, "w") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk) + "\n")

        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(chunks_file)

        # Search for non-existent term
        results = retriever.search("xyzabc123", top_k=5)

        assert len(results) == 0

    def test_delete_index(self, temp_data_dir):
        """Test deleting index."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        index_dir = retriever.index_dir

        # Create dummy index
        index_dir.mkdir(exist_ok=True)
        (index_dir / "test_file").touch()

        assert index_dir.exists()

        # Delete index
        retriever.delete_index()

        assert not index_dir.exists()


class TestHybridRetriever:
    """Test cases for HybridRetriever."""

    def test_initialization(self):
        """Test hybrid retriever initialization."""
        retriever = HybridRetriever(
            bm25_weight=0.4,
            vector_weight=0.6
        )

        assert retriever.bm25_weight == 0.4
        assert retriever.vector_weight == 0.6
        assert retriever.bm25 is not None
        assert retriever.vector is not None

    def test_search_weights_valid(self):
        """Test that weights are used correctly."""
        retriever = HybridRetriever(
            bm25_weight=0.3,
            vector_weight=0.7
        )

        assert retriever.bm25_weight + retriever.vector_weight == 1.0

    def test_get_stats(self):
        """Test getting retrieval stats."""
        retriever = HybridRetriever()
        stats = retriever.get_stats()

        assert stats["bm25_weight"] == retriever.bm25_weight
        assert stats["vector_weight"] == retriever.vector_weight
        assert "vector_collection" in stats

    def test_search_only_bm25(self, temp_data_dir):
        """Test hybrid search with only BM25."""
        chunks_file = temp_data_dir / "test_chunks.jsonl"
        chunks = [
            {
                "text": "Hello world",
                "source": "Test",
                "url": "http://test.com",
                "framework": "test",
                "section": "Intro",
                "chunk_id": 0,
                "metadata": {}
            }
        ]

        with open(chunks_file, "w") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk) + "\n")

        retriever = HybridRetriever(
            bm25_index_dir=str(temp_data_dir / "bm25")
        )

        # Build only BM25 index (skip vector for this test)
        retriever.bm25.build_index(chunks_file)

        # Search with only BM25
        results = retriever.search(
            "hello",
            top_k=5,
            use_bm25=True,
            use_vector=False
        )

        assert len(results) > 0
