#!/usr/bin/env python3
"""Main ingestion script for documentation."""

import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.pipeline import IngestionPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Main ingestion script."""
    parser = argparse.ArgumentParser(
        description="Ingest documentation for RAG system"
    )
    parser.add_argument(
        "--frameworks",
        nargs="+",
        default=["rust", "python"],
        help="Frameworks to ingest (default: rust python)"
    )
    parser.add_argument(
        "--output-dir",
        default="data/processed",
        help="Output directory for processed chunks"
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=800,
        help="Size of each chunk in characters"
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=200,
        help="Overlap between consecutive chunks"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("Starting documentation ingestion pipeline")
    logger.info(f"Frameworks to ingest: {args.frameworks}")

    # Create pipeline
    pipeline = IngestionPipeline(
        output_dir=args.output_dir,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap
    )

    # Ingest frameworks
    try:
        results = pipeline.ingest_multiple(args.frameworks)

        # Print summary
        print("\n" + "="*70)
        print("INGESTION SUMMARY")
        print("="*70)

        for framework, result in results.items():
            status = result.get("status", "unknown")
            if status == "success":
                print(f"\n✓ {framework.upper()}")
                print(f"  Documents fetched: {result.get('documents_fetched', 0)}")
                print(f"  Chunks created: {result.get('chunks_created', 0)}")
                print(f"  Output file: {result.get('output_file', 'N/A')}")
            else:
                print(f"\n✗ {framework.upper()}")
                print(f"  Status: {status}")
                if "error" in result:
                    print(f"  Error: {result['error']}")

        print("\n" + "-"*70)
        print(f"Total documents: {results['total_documents']}")
        print(f"Total chunks: {results['total_chunks']}")
        print("="*70 + "\n")

        logger.info("Ingestion pipeline completed successfully")
        return 0

    except Exception as e:
        logger.error(f"Ingestion pipeline failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
