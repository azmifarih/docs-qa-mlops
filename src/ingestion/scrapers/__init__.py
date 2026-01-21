"""Documentation scrapers."""

from src.ingestion.scrapers.base import BaseScraper, Document
from src.ingestion.scrapers.rust import RustDocScraper
from src.ingestion.scrapers.python import PythonDocScraper

__all__ = [
    "BaseScraper",
    "Document",
    "RustDocScraper",
    "PythonDocScraper",
]
