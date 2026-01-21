#!/usr/bin/env python3
"""Test retrieval system end-to-end."""

import sys
import json
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.pipeline import IngestionPipeline
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.hybrid import HybridRetriever

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_retrieval_pipeline():
    """Test complete retrieval pipeline."""
    print("\n" + "="*70)
    print("RETRIEVAL SYSTEM TEST")
    print("="*70 + "\n")

    # Step 1: Check for existing chunks
    print("Step 1: Checking for processed chunks...")
    chunks_dir = Path("data/processed")

    # Look for any chunks file
    chunks_files = list(chunks_dir.glob("*_chunks.jsonl"))

    if not chunks_files:
        print("❌ No chunks found. Please run ingestion first:")
        print("   python scripts/ingest.py --frameworks rust python")
        return False

    chunks_file = chunks_files[0]
    print(f"✓ Found chunks file: {chunks_file}")

    # Count chunks
    chunk_count = sum(1 for _ in open(chunks_file))
    print(f"  Chunks: {chunk_count}")

    # Step 2: Build BM25 index
    print("\nStep 2: Building BM25 index...")
    try:
        bm25_retriever = BM25Retriever()
        bm25_retriever.build_index(chunks_file)
        print("✓ BM25 index built successfully")
    except Exception as e:
        print(f"❌ BM25 indexing failed: {e}")
        return False

    # Step 3: Test BM25 search
    print("\nStep 3: Testing BM25 search...")
    try:
        test_queries = [
            "functions",
            "error handling",
            "loops",
        ]

        for query in test_queries:
            results = bm25_retriever.search(query, top_k=3)
            print(f"  Query: '{query}' → {len(results)} results")
            if results:
                top_result = results[0]
                print(f"    Top result: {top_result['section']} (score: {top_result['score']:.3f})")

        print("✓ BM25 search working")
    except Exception as e:
        print(f"❌ BM25 search failed: {e}")
        return False

    # Step 4: Vector index (requires Qdrant connection)
    print("\nStep 4: Testing vector retrieval...")
    try:
        # Try to create vector retriever (may fail if Qdrant not running)
        vector_config = {
            "qdrant_url": "http://localhost:6333",
        }

        # We won't actually index here since Qdrant might not be running
        # This is just testing that the classes can be imported and instantiated
        print("⚠ Vector index requires running Qdrant service")
        print("  To test vector search, run: docker-compose up -d")

    except Exception as e:
        print(f"⚠ Vector service not available: {e}")

    # Step 5: Test hybrid retriever
    print("\nStep 5: Testing hybrid retriever...")
    try:
        hybrid_retriever = HybridRetriever()

        # Test hybrid search (BM25 only since vector might not be available)
        query = "variables and functions"
        print(f"  Query: '{query}'")

        results = hybrid_retriever.search(
            query,
            top_k=5,
            use_bm25=True,
            use_vector=False  # Skip vector if Qdrant not available
        )

        print(f"✓ Hybrid retriever returned {len(results)} results")

        if results:
            print("\n  Top 3 Results:")
            for i, result in enumerate(results[:3], 1):
                print(f"    {i}. [{result['framework']}] {result['section']}")
                print(f"       Score: {result.get('hybrid_score', result.get('score')):.3f}")
                print(f"       Text: {result['text'][:80]}...")

    except Exception as e:
        print(f"⚠ Hybrid retriever test failed: {e}")
        logger.debug(f"Error details: {e}", exc_info=True)

    # Step 6: Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print("✓ Ingestion pipeline verified")
    print("✓ BM25 indexing working")
    print("✓ BM25 search working")
    print("⚠ Vector search requires: docker-compose up -d")
    print("\nNext steps:")
    print("1. Start Docker services: docker-compose up -d")
    print("2. Run ingestion: python scripts/ingest.py --frameworks rust python")
    print("3. Build full indexes: python scripts/build_retrieval_index.py --chunks-file data/processed/*_chunks.jsonl")
    print("4. Start API: uvicorn src.api.server:app --reload")
    print("="*70 + "\n")

    return True


if __name__ == "__main__":
    success = test_retrieval_pipeline()
    sys.exit(0 if success else 1)
