"""Rust documentation scraper."""

import requests
from bs4 import BeautifulSoup
from typing import Optional
import logging

from src.ingestion.scrapers.base import BaseScraper, Document

logger = logging.getLogger(__name__)


class RustDocScraper(BaseScraper):
    """Scraper for Rust documentation."""

    def __init__(self):
        """Initialize Rust documentation scraper."""
        super().__init__(
            framework_name="rust",
            base_url="https://doc.rust-lang.org/book"
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Documentation Scraper)"
        })

    def fetch_docs(self) -> list[Document]:
        """Fetch Rust book documentation.

        Returns:
            List of Document objects
        """
        documents = []

        try:
            # Fetch main book page to get chapter links
            index_url = f"{self.base_url}/index.html"
            response = self.session.get(index_url, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, "html.parser")

            # Extract all chapter links
            chapter_links = soup.find_all("a", {"href": True})
            chapter_links = [
                link for link in chapter_links
                if link["href"].endswith(".html") and "ch" in link["href"]
            ]

            logger.info(f"Found {len(chapter_links)} chapters")

            # Process each chapter
            for link in chapter_links[:10]:  # Limit to first 10 chapters for initial ingestion
                try:
                    chapter_url = f"{self.base_url}/{link['href']}"
                    chapter_docs = self._fetch_chapter(chapter_url)
                    documents.extend(chapter_docs)
                except Exception as e:
                    logger.warning(f"Failed to fetch chapter {link['href']}: {e}")

        except Exception as e:
            logger.error(f"Failed to fetch Rust documentation: {e}")

        logger.info(f"Total documents fetched: {len(documents)}")
        return documents

    def _fetch_chapter(self, url: str) -> list[Document]:
        """Fetch and parse a single chapter.

        Args:
            url: URL of chapter to fetch

        Returns:
            List of Document objects from chapter
        """
        response = self.session.get(url, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")

        documents = []

        # Extract main content
        main_content = soup.find("main", {"class": "main-content"})
        if not main_content:
            main_content = soup.find("article")

        if not main_content:
            logger.warning(f"Could not find main content in {url}")
            return documents

        # Get chapter title
        title_elem = soup.find("h1")
        chapter_title = title_elem.get_text() if title_elem else "Unknown"

        # Extract sections
        sections = main_content.find_all("h2")

        for i, section in enumerate(sections):
            section_title = section.get_text()

            # Get text until next h2
            content_parts = []
            elem = section.find_next()
            while elem and elem.name != "h2":
                if elem.name in ["p", "code", "pre", "ul", "ol", "blockquote"]:
                    content_parts.append(elem.get_text())
                elem = elem.find_next_sibling()

            if content_parts:
                text = "\n".join(content_parts)

                doc = Document(
                    text=text,
                    source="Rust Book",
                    url=url,
                    framework="rust",
                    section=section_title,
                    metadata={
                        "chapter": chapter_title,
                        "chapter_url": url,
                        "section_index": i
                    }
                )

                if self.validate_document(doc):
                    documents.append(doc)

        return documents

    def extract_section_metadata(self, document: Document) -> dict:
        """Extract metadata from Rust document.

        Args:
            document: Document to extract metadata from

        Returns:
            Dictionary with extracted metadata
        """
        metadata = document.metadata.copy()
        metadata["framework"] = "rust"
        metadata["source_type"] = "official_documentation"
        metadata["language"] = "rust"

        # Extract code examples if present
        if "```" in document.text:
            metadata["has_code_examples"] = True
            code_blocks = document.text.split("```")
            metadata["code_example_count"] = len(code_blocks) // 2

        return metadata
