# API Documentation

## Overview

The API provides retrieval endpoints for searching technical documentation using hybrid retrieval (BM25 + Vector Search).

## Running the API

### Start the API Server

```bash
# Activate virtual environment
source venv/bin/activate

# Start API with auto-reload (development)
uvicorn src.api.server:app --reload

# Or for production
uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`

Interactive API documentation: `http://localhost:8000/docs`

## Endpoints

### Health Check

**GET** `/health`

Check if API and retrieval system are operational.

**Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "components": {
    "bm25": "ready",
    "vector": "ready",
    "api": "ready"
  }
}
```

### Search / Query

**POST** `/search` or `/query`

Search for documents using hybrid retrieval.

**Request:**
```json
{
  "question": "How do I handle errors in Rust?",
  "framework": "rust",
  "top_k": 10,
  "use_bm25": true,
  "use_vector": true
}
```

**Parameters:**
- `question` (string, required): Search query or question
- `framework` (string, optional): Filter by framework (e.g., "rust", "python")
- `top_k` (integer, default: 10): Number of results to return (1-100)
- `use_bm25` (boolean, default: true): Include BM25 sparse search results
- `use_vector` (boolean, default: true): Include vector dense search results

**Response:**
```json
{
  "question": "How do I handle errors in Rust?",
  "results": [
    {
      "doc_id": "rust_Rust Book_2",
      "text": "Result<T, E> is an enum used for error handling...",
      "source": "Rust Book",
      "url": "https://doc.rust-lang.org/book/ch09-00-error-handling.html",
      "framework": "rust",
      "section": "Error Handling",
      "score": 0.92,
      "hybrid_score": 0.89,
      "bm25_score": 0.85,
      "vector_score": 0.92,
      "metadata": {
        "chapter": "Chapter 9",
        "has_code_examples": true
      }
    }
  ],
  "result_count": 1,
  "status": "success"
}
```

### System Statistics

**GET** `/stats`

Get retrieval system statistics and configuration.

**Response:**
```json
{
  "bm25_weight": 0.3,
  "vector_weight": 0.7,
  "vector_collection": {
    "collection_name": "docs",
    "point_count": 1250,
    "vector_size": 384,
    "distance_metric": "COSINE"
  }
}
```

## Usage Examples

### Python Client

```python
import requests

API_URL = "http://localhost:8000"

# Search query
response = requests.post(
    f"{API_URL}/query",
    json={
        "question": "What is a variable?",
        "framework": "python",
        "top_k": 5
    }
)

results = response.json()
print(f"Found {results['result_count']} results")

for result in results['results']:
    print(f"\n{result['section']}")
    print(f"Score: {result['hybrid_score']:.2f}")
    print(f"Text: {result['text'][:100]}...")
```

### cURL

```bash
# Search query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How do I use functions?",
    "framework": "rust",
    "top_k": 5
  }' | jq

# Health check
curl http://localhost:8000/health | jq

# Get stats
curl http://localhost:8000/stats | jq
```

### JavaScript/Fetch

```javascript
const query = async () => {
  const response = await fetch('http://localhost:8000/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      question: 'How do I use React hooks?',
      framework: 'react',
      top_k: 10
    })
  });

  const results = await response.json();
  console.log(`Found ${results.result_count} results`);
  results.results.forEach(result => {
    console.log(`${result.section}: ${result.text.slice(0, 100)}...`);
  });
};

query();
```

## Score Interpretation

The API returns three types of scores:

### BM25 Score
- Range: 0-∞ (typically 0-20)
- Measures keyword match quality
- Higher is better
- Fast, traditional text search

### Vector Score
- Range: 0-1 (cosine similarity)
- Measures semantic similarity
- Higher is better
- Captures meaning, not just keywords

### Hybrid Score
- Combination of BM25 and vector scores
- Weighted: 30% BM25 + 70% vector (configurable)
- Range: 0-1 (normalized)
- Provides balanced relevance ranking

**Example interpretation:**
- Score 0.9+: Highly relevant
- Score 0.7-0.9: Relevant
- Score 0.5-0.7: Somewhat relevant
- Score < 0.5: Weak match

## Error Handling

### HTTP Status Codes

- `200 OK`: Successful request
- `400 Bad Request`: Invalid request parameters
- `500 Internal Server Error`: Server error during processing
- `503 Service Unavailable`: Retrieval system not initialized

### Error Response

```json
{
  "detail": "Search failed: Connection to Qdrant failed"
}
```

## Performance Considerations

### Latency

- BM25 search: ~10-50ms
- Vector search: ~50-200ms (depends on index size)
- Combined: ~100-300ms typical

### Throughput

- Single instance: 100+ QPS possible
- Database connection pooling recommended for production
- Consider caching for frequently asked questions

### Optimization

- Reduce `top_k` for faster responses
- Use `framework` filter to narrow search space
- Disable `use_vector` if only keyword search needed
- Cache results for identical queries

## Deployment

### Docker

```bash
# Start with docker-compose
docker-compose up -d api

# View logs
docker-compose logs -f api

# Check health
curl http://localhost:8000/health
```

### Kubernetes

See [DEPLOYMENT.md](DEPLOYMENT.md) for Kubernetes setup.

## OpenAPI Documentation

Interactive API documentation available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

These auto-generated pages are created from the API code and are always up-to-date.

## Rate Limiting

Currently no rate limiting is implemented. For production deployment, consider:
- API Gateway rate limiting
- Request quota per user/API key
- Caching layer (Redis) for hot queries

## Authentication

Currently no authentication is implemented. For production:
- Add API key authentication
- Implement OAuth2/JWT
- Consider RBAC for multi-tenant access

## Versioning

API follows semantic versioning:
- Current version: `0.1.0`
- Breaking changes increment major version
- New features increment minor version
- Bugfixes increment patch version
