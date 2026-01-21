#!/usr/bin/env python3
"""Build retrieval indexes (BM25 and Vector) for ingested documentation."""

import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.retrieval.hybrid import HybridRetriever

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Build retrieval indexes."""
    parser = argparse.ArgumentParser(
        description="Build BM25 and vector indexes for documentation"
    )
    parser.add_argument(
        "--chunks-file",
        required=True,
        help="Path to JSONL file with chunked documents"
    )
    parser.add_argument(
        "--bm25-index-dir",
        default="data/bm25_index",
        help="Directory for BM25 index"
    )
    parser.add_argument(
        "--qdrant-url",
        default="http://localhost:6333",
        help="URL to Qdrant server"
    )
    parser.add_argument(
        "--model",
        default="all-MiniLM-L6-v2",
        help="SentenceTransformer model name"
    )
    parser.add_argument(
        "--skip-bm25",
        action="store_true",
        help="Skip BM25 indexing"
    )
    parser.add_argument(
        "--skip-vector",
        action="store_true",
        help="Skip vector indexing"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    chunks_file = Path(args.chunks_file)
    if not chunks_file.exists():
        logger.error(f"Chunks file not found: {chunks_file}")
        return 1

    logger.info("Building retrieval indexes")
    logger.info(f"Chunks file: {chunks_file}")

    try:
        # Create hybrid retriever
        retriever = HybridRetriever(
            bm25_index_dir=args.bm25_index_dir,
            model_name=args.model,
            qdrant_url=args.qdrant_url,
        )

        # Build indexes
        if not args.skip_bm25:
            logger.info("Building BM25 index...")
            retriever.bm25.build_index(chunks_file)
            logger.info("✓ BM25 index built successfully")

        if not args.skip_vector:
            logger.info("Building vector index...")
            retriever.vector.create_collection()
            retriever.vector.index_chunks(chunks_file)
            logger.info("✓ Vector index built successfully")

        # Get stats
        stats = retriever.get_stats()
        print("\n" + "="*70)
        print("RETRIEVAL INDEX BUILD SUMMARY")
        print("="*70)
        print(f"BM25 weight: {stats['bm25_weight']}")
        print(f"Vector weight: {stats['vector_weight']}")
        if stats['vector_collection']:
            print(f"\nVector collection:")
            for key, value in stats['vector_collection'].items():
                print(f"  {key}: {value}")
        print("="*70 + "\n")

        logger.info("Index building completed successfully")
        return 0

    except Exception as e:
        logger.error(f"Failed to build indexes: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
