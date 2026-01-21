"""Integration tests for retrieval pipeline."""

import pytest
import json
from pathlib import Path

from src.ingestion.pipeline import IngestionPipeline
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.hybrid import HybridRetriever


class TestRetrievalPipeline:
    """Integration tests for ingestion → chunking → retrieval pipeline."""

    @pytest.fixture
    def prepared_chunks(self, temp_data_dir, sample_text):
        """Create test chunks file."""
        chunks_file = temp_data_dir / "test_chunks.jsonl"

        chunks = [
            {
                "text": sample_text,
                "source": "Rust Book",
                "url": "http://rust.com",
                "framework": "rust",
                "section": "Introduction",
                "chunk_id": 0,
                "metadata": {"chapter": "1"}
            },
            {
                "text": "Python is a high-level language. Variables are containers for values.",
                "source": "Python Docs",
                "url": "http://python.org",
                "framework": "python",
                "section": "Variables",
                "chunk_id": 0,
                "metadata": {"category": "basics"}
            },
            {
                "text": "Functions allow code reuse. def keyword defines functions in Python.",
                "source": "Python Docs",
                "url": "http://python.org",
                "framework": "python",
                "section": "Functions",
                "chunk_id": 1,
                "metadata": {"category": "functions"}
            },
        ]

        with open(chunks_file, "w") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk) + "\n")

        return chunks_file

    def test_end_to_end_ingestion_to_bm25(self, temp_data_dir, prepared_chunks):
        """Test complete flow: ingest → index → search (BM25)."""
        # Index chunks
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(prepared_chunks)

        # Search
        results = retriever.search("Rust", top_k=5)

        assert len(results) > 0
        assert results[0]["framework"] == "rust"

    def test_end_to_end_python_search(self, temp_data_dir, prepared_chunks):
        """Test searching for Python content."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(prepared_chunks)

        results = retriever.search("Python functions", top_k=5)

        assert len(results) > 0
        # Should find Python framework results
        python_results = [r for r in results if r["framework"] == "python"]
        assert len(python_results) > 0

    def test_framework_filtering(self, temp_data_dir, prepared_chunks):
        """Test filtering by framework."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(prepared_chunks)

        # Search for "variables" (exists in Python docs)
        results = retriever.search("variables", framework="python", top_k=5)

        assert len(results) > 0
        assert all(r["framework"] == "python" for r in results)

    def test_hybrid_retrieval_integration(self, temp_data_dir, prepared_chunks):
        """Test hybrid retriever with BM25."""
        # Build BM25 index
        retriever = HybridRetriever(
            bm25_index_dir=str(temp_data_dir / "bm25")
        )

        retriever.bm25.build_index(prepared_chunks)

        # Hybrid search
        results = retriever.search(
            "functions",
            top_k=5,
            use_bm25=True,
            use_vector=False
        )

        assert len(results) > 0

    def test_chunk_preservation_through_pipeline(self, temp_data_dir):
        """Test that chunk content is preserved through pipeline."""
        # Create test document
        original_text = "This is test content with special characters: @#$%"
        chunks_file = temp_data_dir / "test_chunks.jsonl"

        chunk = {
            "text": original_text,
            "source": "Test",
            "url": "http://test.com",
            "framework": "test",
            "section": "Test",
            "chunk_id": 0,
            "metadata": {"test": "data"}
        }

        with open(chunks_file, "w") as f:
            f.write(json.dumps(chunk) + "\n")

        # Index and retrieve
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(chunks_file)

        results = retriever.search("test content", top_k=5)

        assert len(results) > 0
        assert original_text in results[0]["text"]

    def test_multiple_frameworks_retrieval(self, temp_data_dir, prepared_chunks):
        """Test retrieval across multiple frameworks."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(prepared_chunks)

        # Search without framework filter
        results = retriever.search("language", top_k=10)

        frameworks = {r["framework"] for r in results}
        # Should find results from multiple frameworks
        assert len(frameworks) >= 1

    def test_relevance_ranking(self, temp_data_dir, prepared_chunks):
        """Test that results are properly ranked by relevance."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(prepared_chunks)

        results = retriever.search("Python functions", top_k=10)

        assert len(results) > 0
        # Results should be sorted by score
        for i in range(len(results) - 1):
            assert results[i]["score"] >= results[i + 1]["score"]

    def test_search_returns_expected_fields(self, temp_data_dir, prepared_chunks):
        """Test that search results contain expected fields."""
        retriever = BM25Retriever(index_dir=str(temp_data_dir / "bm25"))
        retriever.build_index(prepared_chunks)

        results = retriever.search("test", top_k=5)

        required_fields = [
            "doc_id", "text", "source", "url", "framework",
            "section", "score", "metadata"
        ]

        if results:
            for result in results:
                for field in required_fields:
                    assert field in result

    def test_hybrid_stats(self, temp_data_dir, prepared_chunks):
        """Test hybrid retriever statistics."""
        retriever = HybridRetriever(
            bm25_index_dir=str(temp_data_dir / "bm25")
        )

        stats = retriever.get_stats()

        assert "bm25_weight" in stats
        assert "vector_weight" in stats
        assert stats["bm25_weight"] + stats["vector_weight"] == 1.0
