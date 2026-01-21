# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**docs-qa-mlops** is a production-grade Retrieval-Augmented Generation (RAG) system for answering technical questions about documentation (Rust, Python, etc.). It demonstrates a complete MLOps pipeline with multi-stage retrieval (BM25 → Vector Search → CrossEncoder Reranking), local LLM inference (Ollama), comprehensive monitoring (Prometheus/Grafana), and model versioning (MLflow).

**Development Phase**: Phase 1-2 (Weeks 1-7 of 10)
- Week 1-2 ✅: Core RAG (ingestion, retrieval, generation)
- Week 3-4 ⬜: Evaluation framework, LLM integration
- Week 5-7 ⬜: MLOps infrastructure (Docker, monitoring, versioning)

## Essential Commands

### Setup & Environment
```bash
# Initial setup (creates venv, installs dependencies)
./scripts/setup.sh

# Activate virtual environment
source venv/bin/activate

# Copy environment config
cp .env.example .env
```

### Data Ingestion
```bash
# Ingest documentation (both frameworks)
python scripts/ingest.py --frameworks rust python

# Ingest specific framework
python scripts/ingest.py --frameworks rust
python scripts/ingest.py --frameworks python

# Build retrieval indexes (after ingestion)
python scripts/build_retrieval_index.py \
  --chunks-file data/processed/rust_chunks.jsonl \
  --chunks-file data/processed/python_chunks.jsonl

# Test retrieval pipeline end-to-end
python scripts/test_retrieval.py
```

### Testing
```bash
# Run all tests with coverage
pytest tests/ -v --cov=src

# Run unit tests only (fast)
pytest tests/unit/ -v

# Run specific test file
pytest tests/unit/test_retrieval.py -v

# Generate coverage report (HTML)
pytest --cov=src --cov-report=html
# Open: htmlcov/index.html
```

### Code Quality
```bash
# Format code (Black - line length 100)
black src/ tests/

# Lint code (Ruff - PEP8)
ruff check src/ tests/

# Type checking (MyPy)
mypy src/

# Run all quality checks (also see: scripts/quality_check.sh)
black src/ tests/ && ruff check src/ tests/ && mypy src/
```

### Docker Services
```bash
# Start all services (Qdrant, Elasticsearch, Redis, Ollama, API, Prometheus, Grafana, MLflow)
docker-compose up -d

# View logs for specific service
docker-compose logs -f qdrant

# Stop all services
docker-compose down

# Hard reset (remove volumes)
docker-compose down -v && docker-compose up -d

# Health check key services
curl http://localhost:6333/health  # Qdrant
curl http://localhost:9200/_health  # Elasticsearch
curl http://localhost:11434/api/tags  # Ollama
```

### API Development
```bash
# Start API server with auto-reload
uvicorn src.api.server:app --reload

# Start with specific workers
uvicorn src.api.server:app --workers 4

# Query the API
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How do I handle errors?",
    "framework": "rust",
    "top_k": 10,
    "use_bm25": true,
    "use_vector": true
  }'
```

### Dashboard Access
```
# Grafana (monitoring dashboards)
http://localhost:3000  (admin/admin)

# Prometheus (metrics)
http://localhost:9090

# MLflow (model registry & experiments)
http://localhost:5000

# FastAPI auto-docs
http://localhost:8000/docs
```

## Architecture Essentials

### System Layers (Top to Bottom)

1. **API Layer** (`src/api/`)
   - FastAPI server with async endpoints
   - Request validation (Pydantic schemas)
   - Health checks and monitoring hooks
   - Auto-generated docs at `/docs`

2. **Retrieval Pipeline** (`src/retrieval/`)
   - **BM25**: `bm25.py` - Sparse keyword search via Elasticsearch
   - **Vector**: `vector.py` - Dense semantic search via Qdrant
   - **Hybrid**: `hybrid.py` - Orchestrates both + CrossEncoder reranking
   - Returns ranked results with scores

3. **Ingestion Pipeline** (`src/ingestion/`)
   - **Chunking**: `chunking.py` - RecursiveCharacterTextSplitter (800 chars, 200 overlap)
   - **Scrapers**: `scrapers/` - Framework-specific documentation fetchers
     - `base.py` - Abstract base class for all scrapers
     - `rust.py` - Rust Book scraper
     - `python.py` - Python docs scraper
   - **Pipeline**: `pipeline.py` - Orchestrates scraping → chunking → storage
   - Output: JSONL format (one chunk per line) to `data/processed/`

4. **Infrastructure**
   - **Qdrant** (Port 6333): Vector database for embeddings
   - **Elasticsearch** (Port 9200): BM25 sparse index
   - **Redis** (Port 6379): Caching layer
   - **Ollama** (Port 11434): Local LLM inference

5. **Future Components** (Weeks 3-7)
   - **Generation**: LLM prompt engineering + response synthesis
   - **Evaluation**: Retrieval metrics (MRR, NDCG) + answer quality (BLEU, ROUGE)
   - **Monitoring**: Prometheus metrics collection
   - **Model Registry**: MLflow for versioning and A/B testing

### Data Flow
```
Documentation (Rust Book, Python Docs)
  ↓
Scraper (fetch HTML)
  ↓
Chunking (semantic 800-char chunks with 200 overlap)
  ↓
JSONL Storage (data/processed/*.jsonl)
  ↓
Embedding Generation (all-MiniLM-L6-v2, 384-dim)
  ↓
Qdrant Index (vector search)
Elasticsearch Index (BM25 keyword search)
  ↓
Query Processing
  ├→ BM25 Search (Elasticsearch)
  ├→ Vector Search (Qdrant)
  ├→ Reranking (CrossEncoder)
  └→ Hybrid Results (merged + scored)
  ↓
Response (with citations)
```

### Key Configuration (.env)
- **`CHUNK_SIZE=800`**, **`CHUNK_OVERLAP=200`**: Ingestion parameters
- **`EMBEDDING_MODEL=all-MiniLM-L6-v2`**: 384-dim embeddings
- **`RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2`**: Relevance scoring
- **`EMBEDDING_BATCH_SIZE=32`**: Memory tuning (reduce if OOM)
- **`OLLAMA_MODEL=mistral`**: LLM for generation

## Module Organization

```
src/
├── api/                    # FastAPI endpoints & schemas
│   ├── server.py          # Main FastAPI app
│   └── schemas.py         # Pydantic request/response models
├── ingestion/             # Documentation fetching & chunking
│   ├── pipeline.py        # Orchestrates scraping → chunking
│   ├── chunking.py        # Text splitting logic
│   └── scrapers/
│       ├── base.py        # Abstract scraper base class
│       ├── rust.py        # Rust Book scraper
│       └── python.py      # Python docs scraper
├── retrieval/             # Search & ranking
│   ├── bm25.py           # Elasticsearch BM25 search
│   ├── vector.py         # Qdrant vector search
│   └── hybrid.py         # Multi-stage retrieval orchestration
├── generation/           # (Week 3) LLM response synthesis
├── evaluation/           # (Week 4) Metrics & benchmarks
└── monitoring/           # (Week 5) Prometheus metrics

tests/
├── unit/                 # Fast, isolated tests
│   ├── test_chunking.py
│   ├── test_ingestion.py
│   ├── test_retrieval.py
│   └── conftest.py      # pytest fixtures
└── integration/          # End-to-end tests (slower)
    └── test_retrieval_pipeline.py

scripts/
├── ingest.py            # CLI for documentation ingestion
├── build_retrieval_index.py  # Build search indexes
├── test_retrieval.py    # E2E retrieval tests
├── setup.sh             # Initial setup script
└── quality_check.sh     # Run all code quality checks
```

## Development Patterns

### Adding a New Framework Scraper
1. Create `src/ingestion/scrapers/newframework.py` inheriting from `base.py`
2. Implement `_fetch_raw_docs()` to download framework docs
3. Implement `_parse_sections()` to extract content structure
4. Register in `src/ingestion/pipeline.py` with framework name
5. Add unit tests in `tests/unit/test_ingestion.py`

### Adding a New API Endpoint
1. Define request/response Pydantic models in `src/api/schemas.py`
2. Add endpoint to `src/api/server.py` with async handler
3. Use dependency injection for database/service connections
4. FastAPI auto-docs will update at `/docs`

### Testing Strategy
- **Unit Tests**: Test individual functions in isolation (chunking, BM25, vector search)
- **Integration Tests**: Test pipeline chains (ingest → retrieve → rank)
- **Fixtures**: Use `conftest.py` for shared test data and mock services

## Critical Files to Know

- **`pyproject.toml`**: Tool config (Black 100-char line length, Ruff rules, pytest, coverage)
- **`requirements.txt`**: All dependencies
- **`.env.example`**: Configuration template (copy to `.env`)
- **`docs/ARCHITECTURE.md`**: Detailed system design
- **`docs/DEVELOPMENT.md`**: Extended development guide
- **`README.md`**: Project overview and quick start

## Quality Standards

- **Code Style**: Black (100-char lines), Ruff (PEP8)
- **Type Checking**: MyPy enforced
- **Test Coverage**: Minimum 85% target
- **Testing**: All tests use pytest with async support
- **Documentation**: Docstrings on public APIs, auto-docs for endpoints

## Important Context for This Phase

**Current Focus** (Weeks 1-2): Core retrieval pipeline
- BM25 search working with Elasticsearch
- Vector search working with Qdrant
- Hybrid ranking combining both methods
- FastAPI endpoints for querying

**Next** (Week 3): LLM generation + citation
- Integrate Ollama for local inference
- Design citation-aware prompts
- Generate responses from top-K retrieved docs

**Then** (Week 4): Evaluation framework
- Implement retrieval metrics (MRR, NDCG, Precision@K)
- Answer quality metrics (semantic similarity, BLEU)
- Automated benchmark suite

## Git Workflow

- Create feature branches: `git checkout -b feature/your-feature`
- Commit messages follow pattern: `feat:` / `fix:` / `docs:` / `test:`
- All tests must pass before merge
- CI/CD runs automatically on PR
