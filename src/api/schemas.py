"""Request/response schemas for API."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class QueryRequest(BaseModel):
    """Request schema for search query."""

    question: str = Field(..., description="Search query/question")
    framework: Optional[str] = Field(
        None, description="Filter by framework (e.g., 'rust', 'python')"
    )
    top_k: int = Field(10, ge=1, le=100, description="Number of results to return")
    use_bm25: bool = Field(True, description="Include BM25 search")
    use_vector: bool = Field(True, description="Include vector search")


class SearchResult(BaseModel):
    """Result from retrieval."""

    doc_id: str
    text: str
    source: str
    url: str
    framework: str
    section: str
    score: float
    hybrid_score: Optional[float] = None
    bm25_score: Optional[float] = None
    vector_score: Optional[float] = None
    metadata: Dict[str, Any]


class QueryResponse(BaseModel):
    """Response schema for search query."""

    question: str
    results: List[SearchResult]
    result_count: int
    status: str = "success"


class HealthResponse(BaseModel):
    """Response schema for health check."""

    status: str
    version: str
    components: Dict[str, str]
