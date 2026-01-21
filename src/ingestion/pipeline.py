"""Ingestion pipeline orchestration."""

import json
import logging
from pathlib import Path
from typing import Optional

from src.ingestion.chunking import SemanticChunker, Chunk
from src.ingestion.scrapers.base import BaseScraper, Document
from src.ingestion.scrapers.rust import RustDocScraper
from src.ingestion.scrapers.python import PythonDocScraper

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Orchestrates documentation ingestion, chunking, and storage."""

    SCRAPERS = {
        "rust": RustDocScraper,
        "python": PythonDocScraper,
    }

    def __init__(
        self,
        output_dir: str = "data/processed",
        chunk_size: int = 800,
        chunk_overlap: int = 200
    ):
        """Initialize ingestion pipeline.

        Args:
            output_dir: Directory to save processed documents
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.chunker = SemanticChunker(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        self.total_documents = 0
        self.total_chunks = 0

    def ingest_framework(self, framework_name: str) -> dict:
        """Ingest documentation for a specific framework.

        Args:
            framework_name: Name of framework to ingest

        Returns:
            Dictionary with ingestion statistics
        """
        if framework_name not in self.SCRAPERS:
            raise ValueError(f"Unknown framework: {framework_name}")

        logger.info(f"Starting ingestion for {framework_name}")

        # Get scraper
        scraper_class = self.SCRAPERS[framework_name]
        scraper = scraper_class()

        # Fetch documents
        documents = scraper.fetch_docs()
        logger.info(f"Fetched {len(documents)} raw documents for {framework_name}")

        if not documents:
            logger.warning(f"No documents fetched for {framework_name}")
            return {
                "framework": framework_name,
                "documents_fetched": 0,
                "chunks_created": 0,
                "status": "failed"
            }

        # Process documents
        all_chunks = []
        for doc in documents:
            # Extract metadata
            metadata = scraper.extract_section_metadata(doc)

            # Create chunks
            chunks = self.chunker.create_chunks(
                text=doc.text,
                source=doc.source,
                url=doc.url,
                framework=doc.framework,
                section=doc.section,
                metadata=metadata
            )

            all_chunks.extend(chunks)

        logger.info(f"Created {len(all_chunks)} chunks from {len(documents)} documents")

        # Save chunks
        output_file = self.output_dir / f"{framework_name}_chunks.jsonl"
        self._save_chunks(all_chunks, output_file)

        # Update statistics
        self.total_documents += len(documents)
        self.total_chunks += len(all_chunks)

        return {
            "framework": framework_name,
            "documents_fetched": len(documents),
            "chunks_created": len(all_chunks),
            "output_file": str(output_file),
            "status": "success"
        }

    def ingest_multiple(self, frameworks: list[str]) -> dict:
        """Ingest documentation for multiple frameworks.

        Args:
            frameworks: List of framework names to ingest

        Returns:
            Dictionary with results for each framework
        """
        results = {}

        for framework in frameworks:
            try:
                result = self.ingest_framework(framework)
                results[framework] = result
            except Exception as e:
                logger.error(f"Failed to ingest {framework}: {e}")
                results[framework] = {
                    "framework": framework,
                    "status": "error",
                    "error": str(e)
                }

        # Save summary
        summary_file = self.output_dir / "ingestion_summary.json"
        summary = {
            "frameworks_ingested": list(results.keys()),
            "total_documents": self.total_documents,
            "total_chunks": self.total_chunks,
            "results": results
        }

        with open(summary_file, "w") as f:
            json.dump(summary, f, indent=2)

        logger.info(f"Ingestion complete. Summary saved to {summary_file}")
        return summary

    def _save_chunks(self, chunks: list[Chunk], output_file: Path) -> None:
        """Save chunks to JSONL file.

        Args:
            chunks: List of chunks to save
            output_file: Path to output file
        """
        with open(output_file, "w") as f:
            for chunk in chunks:
                chunk_dict = {
                    "text": chunk.text,
                    "source": chunk.source,
                    "url": chunk.url,
                    "framework": chunk.framework,
                    "section": chunk.section,
                    "chunk_id": chunk.chunk_id,
                    "total_chunks": chunk.total_chunks,
                    "metadata": chunk.metadata
                }
                f.write(json.dumps(chunk_dict) + "\n")

        logger.info(f"Saved {len(chunks)} chunks to {output_file}")

    def load_chunks_from_file(self, file_path: Path) -> list[dict]:
        """Load chunks from JSONL file.

        Args:
            file_path: Path to JSONL file

        Returns:
            List of chunk dictionaries
        """
        chunks = []

        with open(file_path, "r") as f:
            for line in f:
                if line.strip():
                    chunk = json.loads(line)
                    chunks.append(chunk)

        return chunks

    def get_ingestion_status(self) -> dict:
        """Get current ingestion status.

        Returns:
            Dictionary with status information
        """
        # List processed files
        processed_files = list(self.output_dir.glob("*_chunks.jsonl"))

        frameworks = {
            f.stem.replace("_chunks", ""): {
                "file": str(f),
                "chunks": len(self.load_chunks_from_file(f))
            }
            for f in processed_files
        }

        return {
            "output_dir": str(self.output_dir),
            "total_documents": self.total_documents,
            "total_chunks": self.total_chunks,
            "frameworks": frameworks
        }
