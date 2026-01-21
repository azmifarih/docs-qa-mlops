"""Semantic text chunking for documents."""

import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """Represents a text chunk with metadata."""

    text: str
    source: str
    url: str
    framework: str
    section: str
    chunk_id: int
    total_chunks: int
    metadata: dict


class SemanticChunker:
    """Semantic chunking using recursive character splitting."""

    def __init__(
        self,
        chunk_size: int = 800,
        chunk_overlap: int = 200,
        separators: Optional[list[str]] = None
    ):
        """Initialize chunker.

        Args:
            chunk_size: Size of each chunk in characters
            chunk_overlap: Overlap between consecutive chunks
            separators: List of separators to split on (tried in order)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]

        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")

    def chunk_text(self, text: str) -> list[str]:
        """Split text into chunks using recursive splitting.

        Args:
            text: Text to chunk

        Returns:
            List of text chunks
        """
        if not text.strip():
            return []

        chunks = []
        current_chunks = self._split_text(text, self.separators)

        for chunk in current_chunks:
            if len(chunk) > self.chunk_size:
                # If a single separator didn't work, try next separator
                sub_chunks = self._split_text(chunk, self.separators[1:])
                chunks.extend(sub_chunks)
            else:
                chunks.append(chunk)

        # Apply overlap
        overlapped_chunks = self._apply_overlap(chunks)
        return overlapped_chunks

    def _split_text(self, text: str, separators: list[str]) -> list[str]:
        """Recursively split text using separators.

        Args:
            text: Text to split
            separators: List of separators to try (in order)

        Returns:
            List of split text chunks
        """
        good_splits = []

        for separator in separators:
            if separator in text:
                splits = text.split(separator)
                good_splits = [s for s in splits if s]
                break

        if not good_splits:
            return [text] if text.strip() else []

        # Recursively merge chunks that are too small
        merged_text = self._merge_chunks(good_splits)
        return merged_text

    def _merge_chunks(self, chunks: list[str]) -> list[str]:
        """Merge small chunks to meet minimum size requirements.

        Args:
            chunks: List of chunks to merge

        Returns:
            List of merged chunks
        """
        merged = []
        current = ""

        for chunk in chunks:
            if len(current) + len(chunk) + 1 <= self.chunk_size:
                current += chunk + " " if current else chunk
            else:
                if current:
                    merged.append(current.strip())
                current = chunk

        if current:
            merged.append(current.strip())

        return merged

    def _apply_overlap(self, chunks: list[str]) -> list[str]:
        """Apply overlap between consecutive chunks.

        Args:
            chunks: List of chunks

        Returns:
            List of chunks with overlap applied
        """
        if not chunks or self.chunk_overlap == 0:
            return chunks

        overlapped = [chunks[0]]

        for i in range(1, len(chunks)):
            prev_chunk = chunks[i - 1]
            curr_chunk = chunks[i]

            # Find overlap from end of previous chunk
            overlap_start = max(0, len(prev_chunk) - self.chunk_overlap)
            overlap_text = prev_chunk[overlap_start:]

            # Create overlapped chunk
            merged_chunk = overlap_text + curr_chunk
            overlapped.append(merged_chunk)

        return overlapped

    def create_chunks(
        self,
        text: str,
        source: str,
        url: str,
        framework: str,
        section: str,
        metadata: dict
    ) -> list[Chunk]:
        """Create chunks from document with metadata.

        Args:
            text: Document text
            source: Source name
            url: Source URL
            framework: Framework name
            section: Section name
            metadata: Additional metadata

        Returns:
            List of Chunk objects
        """
        text_chunks = self.chunk_text(text)

        if not text_chunks:
            logger.warning(f"No chunks created for {source}/{section}")
            return []

        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunk = Chunk(
                text=chunk_text,
                source=source,
                url=url,
                framework=framework,
                section=section,
                chunk_id=i,
                total_chunks=len(text_chunks),
                metadata={
                    **metadata,
                    "chunk_id": i,
                    "total_chunks": len(text_chunks),
                }
            )
            chunks.append(chunk)

        logger.debug(f"Created {len(chunks)} chunks from {source}/{section}")
        return chunks
