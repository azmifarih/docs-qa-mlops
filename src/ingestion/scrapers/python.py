"""Python documentation scraper."""

import requests
from bs4 import BeautifulSoup
import logging

from src.ingestion.scrapers.base import BaseScraper, Document

logger = logging.getLogger(__name__)


class PythonDocScraper(BaseScraper):
    """Scraper for Python official documentation."""

    def __init__(self):
        """Initialize Python documentation scraper."""
        super().__init__(
            framework_name="python",
            base_url="https://docs.python.org/3"
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Documentation Scraper)"
        })

    def fetch_docs(self) -> list[Document]:
        """Fetch Python documentation.

        Returns:
            List of Document objects
        """
        documents = []

        # Key Python documentation sections
        sections_to_scrape = [
            "tutorial/index.html",
            "library/stdtypes.html",
            "library/functions.html",
            "tutorial/errors.html",
            "library/exceptions.html",
        ]

        for section in sections_to_scrape:
            try:
                url = f"{self.base_url}/{section}"
                section_docs = self._fetch_section(url)
                documents.extend(section_docs)
            except Exception as e:
                logger.warning(f"Failed to fetch {section}: {e}")

        logger.info(f"Total Python documentation fetched: {len(documents)}")
        return documents

    def _fetch_section(self, url: str) -> list[Document]:
        """Fetch and parse a documentation section.

        Args:
            url: URL of section to fetch

        Returns:
            List of Document objects from section
        """
        response = self.session.get(url, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")

        documents = []

        # Get page title
        title_elem = soup.find("h1")
        page_title = title_elem.get_text() if title_elem else "Unknown"

        # Extract main content
        main_content = soup.find("main")
        if not main_content:
            main_content = soup.find("div", {"class": "body"})

        if not main_content:
            logger.warning(f"Could not find main content in {url}")
            return documents

        # Get all sections (h2 and h3)
        sections = main_content.find_all(["h2", "h3"])

        for section in sections:
            section_title = section.get_text()
            section_level = section.name

            # Extract content until next section of same or higher level
            content_parts = []
            elem = section.find_next()

            while elem and elem.name not in ["h2", "h3"]:
                # For h3, stop at next h2
                if section_level == "h3" and elem.name == "h2":
                    break

                if elem.name in ["p", "code", "pre", "ul", "ol", "blockquote", "dl", "dt", "dd"]:
                    text = elem.get_text()
                    if text.strip():
                        content_parts.append(text)

                elem = elem.find_next_sibling()

            if content_parts:
                text = "\n".join(content_parts)

                doc = Document(
                    text=text,
                    source="Python Official Docs",
                    url=url,
                    framework="python",
                    section=section_title,
                    metadata={
                        "page_title": page_title,
                        "page_url": url,
                        "section_level": section_level,
                        "python_version": "3"
                    }
                )

                if self.validate_document(doc):
                    documents.append(doc)

        return documents

    def extract_section_metadata(self, document: Document) -> dict:
        """Extract metadata from Python document.

        Args:
            document: Document to extract metadata from

        Returns:
            Dictionary with extracted metadata
        """
        metadata = document.metadata.copy()
        metadata["framework"] = "python"
        metadata["source_type"] = "official_documentation"
        metadata["language"] = "python"

        # Detect if this is about built-in functions
        if "built-in" in document.section.lower() or "function" in document.section.lower():
            metadata["category"] = "builtin"

        # Detect if this is about exceptions
        if "exception" in document.section.lower() or "error" in document.section.lower():
            metadata["category"] = "exceptions"

        # Extract code examples
        if ">>>" in document.text or "def " in document.text:
            metadata["has_code_examples"] = True
            code_lines = [line for line in document.text.split("\n")
                          if ">>>" in line or line.strip().startswith("def ")]
            metadata["code_example_count"] = len(code_lines)

        return metadata
