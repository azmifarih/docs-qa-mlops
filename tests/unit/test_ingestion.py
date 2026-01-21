"""Tests for ingestion pipeline."""

import pytest
import json
from pathlib import Path
from src.ingestion.pipeline import IngestionPipeline
from src.ingestion.chunking import SemanticChunker


class TestIngestionPipeline:
    """Test cases for IngestionPipeline."""

    def test_initialization(self, temp_data_dir):
        """Test pipeline initialization."""
        pipeline = IngestionPipeline(output_dir=str(temp_data_dir))

        assert pipeline.output_dir == temp_data_dir
        assert isinstance(pipeline.chunker, SemanticChunker)
        assert pipeline.total_documents == 0
        assert pipeline.total_chunks == 0

    def test_save_and_load_chunks(self, temp_data_dir, sample_text):
        """Test saving and loading chunks."""
        pipeline = IngestionPipeline(output_dir=str(temp_data_dir))

        # Create chunks
        chunks = pipeline.chunker.create_chunks(
            text=sample_text,
            source="Test",
            url="http://test.com",
            framework="test",
            section="Test",
            metadata={}
        )

        # Save chunks
        output_file = temp_data_dir / "test_chunks.jsonl"
        pipeline._save_chunks(chunks, output_file)

        assert output_file.exists()

        # Load chunks
        loaded_chunks = pipeline.load_chunks_from_file(output_file)

        assert len(loaded_chunks) == len(chunks)
        assert loaded_chunks[0]["framework"] == "test"
        assert loaded_chunks[0]["source"] == "Test"

    def test_save_chunks_json_format(self, temp_data_dir, sample_text):
        """Test that chunks are saved in JSONL format."""
        pipeline = IngestionPipeline(output_dir=str(temp_data_dir))

        chunks = pipeline.chunker.create_chunks(
            text=sample_text,
            source="Test",
            url="http://test.com",
            framework="test",
            section="Test",
            metadata={"key": "value"}
        )

        output_file = temp_data_dir / "test_chunks.jsonl"
        pipeline._save_chunks(chunks, output_file)

        # Verify JSONL format
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == len(chunks)

            for line in lines:
                data = json.loads(line)
                assert "text" in data
                assert "source" in data
                assert "framework" in data
                assert "metadata" in data

    def test_ingestion_status(self, temp_data_dir, sample_text):
        """Test getting ingestion status."""
        pipeline = IngestionPipeline(output_dir=str(temp_data_dir))

        # Create some test chunks
        chunks = pipeline.chunker.create_chunks(
            text=sample_text,
            source="Test",
            url="http://test.com",
            framework="test",
            section="Test",
            metadata={}
        )

        output_file = temp_data_dir / "test_chunks.jsonl"
        pipeline._save_chunks(chunks, output_file)

        # Get status
        status = pipeline.get_ingestion_status()

        assert status["output_dir"] == str(temp_data_dir)
        assert "test" in status["frameworks"]
        assert status["frameworks"]["test"]["chunks"] == len(chunks)

    def test_invalid_framework(self):
        """Test that invalid framework raises error."""
        pipeline = IngestionPipeline()

        with pytest.raises(ValueError):
            pipeline.ingest_framework("nonexistent_framework")

    def test_multiple_frameworks_partial_failure(self, temp_data_dir):
        """Test handling partial failure in multiple ingestions."""
        pipeline = IngestionPipeline(output_dir=str(temp_data_dir))

        # Try to ingest with one valid and one invalid framework
        results = pipeline.ingest_multiple(["rust", "nonexistent"])

        # Should have results for both
        assert "rust" in results
        assert "nonexistent" in results

        # Invalid framework should have error status
        assert results["nonexistent"]["status"] == "error"

    def test_chunk_preservation_in_roundtrip(self, temp_data_dir, sample_text):
        """Test that chunks are preserved through save/load cycle."""
        pipeline = IngestionPipeline(output_dir=str(temp_data_dir))

        # Create original chunks
        original_chunks = pipeline.chunker.create_chunks(
            text=sample_text,
            source="Original",
            url="http://original.com",
            framework="original",
            section="Original Section",
            metadata={"original_key": "original_value"}
        )

        # Save and load
        output_file = temp_data_dir / "roundtrip_test.jsonl"
        pipeline._save_chunks(original_chunks, output_file)
        loaded_chunks = pipeline.load_chunks_from_file(output_file)

        # Verify preservation
        assert len(loaded_chunks) == len(original_chunks)

        for original, loaded in zip(original_chunks, loaded_chunks):
            assert loaded["text"] == original.text
            assert loaded["source"] == original.source
            assert loaded["framework"] == original.framework
            assert loaded["section"] == original.section
            assert loaded["metadata"]["original_key"] == "original_value"
