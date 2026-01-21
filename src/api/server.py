"""FastAPI application for documentation Q&A system."""

import logging
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.api.schemas import QueryRequest, QueryResponse, HealthResponse, SearchResult
from src.retrieval.hybrid import HybridRetriever

logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Documentation Q&A System",
    description="RAG system for technical documentation with MLOps pipeline",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global retriever instance
retriever: Optional[HybridRetriever] = None


@app.on_event("startup")
async def startup_event():
    """Initialize retriever on startup."""
    global retriever

    logger.info("Initializing retriever...")

    try:
        retriever = HybridRetriever(
            bm25_weight=0.3,
            vector_weight=0.7,
        )
        logger.info("Retriever initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize retriever: {e}")
        raise


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    if retriever is None:
        raise HTTPException(status_code=503, detail="Retriever not initialized")

    try:
        stats = retriever.get_stats()
        return HealthResponse(
            status="healthy",
            version="0.1.0",
            components={
                "bm25": "ready",
                "vector": "ready",
                "api": "ready",
            }
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Health check failed")


@app.post("/search", response_model=QueryResponse)
async def search(request: QueryRequest):
    """Search endpoint for document retrieval.

    Args:
        request: QueryRequest with question and optional filters

    Returns:
        QueryResponse with search results
    """
    if retriever is None:
        raise HTTPException(status_code=503, detail="Retriever not initialized")

    logger.info(f"Search query: {request.question}")

    try:
        results = retriever.search(
            query=request.question,
            framework=request.framework,
            top_k=request.top_k,
            use_bm25=request.use_bm25,
            use_vector=request.use_vector,
        )

        # Convert results to schema
        search_results = [
            SearchResult(**result) for result in results
        ]

        return QueryResponse(
            question=request.question,
            results=search_results,
            result_count=len(search_results),
            status="success"
        )

    except Exception as e:
        logger.error(f"Search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Alias for search endpoint."""
    return await search(request)


@app.get("/stats")
async def get_stats():
    """Get retrieval system statistics."""
    if retriever is None:
        raise HTTPException(status_code=503, detail="Retriever not initialized")

    try:
        return retriever.get_stats()
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get stats")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
