"""Base scraper class for documentation sources."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class Document:
    """Represents a document chunk with metadata."""

    text: str
    source: str
    url: str
    framework: str
    section: str
    metadata: dict


class BaseScraper(ABC):
    """Abstract base class for documentation scrapers."""

    def __init__(self, framework_name: str, base_url: str):
        """Initialize scraper.

        Args:
            framework_name: Name of framework (e.g., 'python', 'rust')
            base_url: Base URL of documentation
        """
        self.framework_name = framework_name
        self.base_url = base_url
        self.logger = logger

    @abstractmethod
    def fetch_docs(self) -> list[Document]:
        """Fetch and parse documentation.

        Returns:
            List of Document objects with content and metadata
        """
        pass

    @abstractmethod
    def extract_section_metadata(self, document: Document) -> dict:
        """Extract metadata from document section.

        Args:
            document: Document to extract metadata from

        Returns:
            Dictionary with extracted metadata
        """
        pass

    def validate_document(self, doc: Document) -> bool:
        """Validate document has required fields.

        Args:
            doc: Document to validate

        Returns:
            True if valid, False otherwise
        """
        required_fields = ["text", "source", "url", "framework", "section"]
        for field in required_fields:
            if not getattr(doc, field, None):
                self.logger.warning(f"Document missing required field: {field}")
                return False

        if len(doc.text.strip()) == 0:
            self.logger.warning("Document has empty text")
            return False

        return True
