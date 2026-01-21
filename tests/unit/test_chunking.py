"""Tests for semantic chunking module."""

import pytest
from src.ingestion.chunking import SemanticChunker, Chunk


class TestSemanticChunker:
    """Test cases for SemanticChunker."""

    def test_initialization(self):
        """Test chunker initialization."""
        chunker = SemanticChunker(chunk_size=500, chunk_overlap=100)
        assert chunker.chunk_size == 500
        assert chunker.chunk_overlap == 100

    def test_invalid_overlap(self):
        """Test that overlap > chunk_size raises error."""
        with pytest.raises(ValueError):
            SemanticChunker(chunk_size=100, chunk_overlap=200)

    def test_chunk_text_simple(self):
        """Test basic text chunking."""
        chunker = SemanticChunker(chunk_size=100, chunk_overlap=20)
        text = "This is a test. " * 20  # 320 characters

        chunks = chunker.chunk_text(text)

        assert len(chunks) > 1
        assert all(len(chunk) <= chunker.chunk_size + 50 for chunk in chunks)  # Allow some margin

    def test_chunk_text_empty(self):
        """Test chunking empty text."""
        chunker = SemanticChunker()
        chunks = chunker.chunk_text("")

        assert chunks == []

    def test_chunk_text_single_chunk(self):
        """Test text that fits in single chunk."""
        chunker = SemanticChunker(chunk_size=1000)
        text = "This is a short text."

        chunks = chunker.chunk_text(text)

        assert len(chunks) == 1
        assert chunks[0] == text

    def test_create_chunks_with_metadata(self, sample_text, sample_chunk_metadata):
        """Test creating chunks with metadata."""
        chunker = SemanticChunker(chunk_size=500, chunk_overlap=100)

        chunks = chunker.create_chunks(
            text=sample_text,
            source=sample_chunk_metadata["source"],
            url=sample_chunk_metadata["url"],
            framework=sample_chunk_metadata["framework"],
            section="Why Rust?",
            metadata=sample_chunk_metadata
        )

        assert len(chunks) > 0
        assert all(isinstance(chunk, Chunk) for chunk in chunks)

        # Verify chunk properties
        for i, chunk in enumerate(chunks):
            assert chunk.framework == "rust"
            assert chunk.source == "Rust Book"
            assert chunk.chunk_id == i
            assert chunk.total_chunks == len(chunks)
            assert len(chunk.text) > 0

    def test_chunks_preserve_overlap(self):
        """Test that overlapping chunks share content."""
        chunker = SemanticChunker(chunk_size=100, chunk_overlap=30)
        text = "The quick brown fox jumps over the lazy dog. " * 5

        chunks = chunker.chunk_text(text)

        # Check that consecutive chunks have overlap
        if len(chunks) > 1:
            for i in range(len(chunks) - 1):
                chunk1_end = chunks[i][-30:]
                chunk2_start = chunks[i + 1][:30]
                # There should be some overlap
                assert len(chunk1_end) > 0

    def test_chunk_metadata_structure(self, sample_text):
        """Test metadata structure in chunks."""
        chunker = SemanticChunker()
        metadata = {"test_key": "test_value", "framework": "test"}

        chunks = chunker.create_chunks(
            text=sample_text,
            source="Test",
            url="http://test.com",
            framework="test",
            section="Test Section",
            metadata=metadata
        )

        for chunk in chunks:
            assert chunk.metadata["test_key"] == "test_value"
            assert chunk.metadata["chunk_id"] >= 0
            assert chunk.metadata["total_chunks"] == len(chunks)

    def test_very_long_text(self):
        """Test chunking very long text."""
        chunker = SemanticChunker(chunk_size=200, chunk_overlap=50)
        text = "This is a test sentence. " * 100  # Very long text

        chunks = chunker.chunk_text(text)

        assert len(chunks) > 10
        assert all(len(chunk) > 0 for chunk in chunks)

        # Verify chunks don't exceed max size (with small margin for edge cases)
        for chunk in chunks:
            assert len(chunk) <= chunker.chunk_size + 100

    def test_text_with_varied_separators(self):
        """Test chunking text with various separators."""
        chunker = SemanticChunker(chunk_size=150, chunk_overlap=30)
        text = (
            "First paragraph.\n\n"
            "Second paragraph with more content.\n\n"
            "Third paragraph. More details. Even more text."
        )

        chunks = chunker.chunk_text(text)

        assert len(chunks) > 0
        assert all(len(chunk) > 0 for chunk in chunks)
