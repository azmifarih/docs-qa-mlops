# Development Guide

## Local Setup

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- Git

### Quick Start

```bash
# Clone repository
git clone https://github.com/yourusername/docs-qa-mlops
cd docs-qa-mlops

# Run setup script
./scripts/setup.sh

# Activate virtual environment
source venv/bin/activate
```

## Development Workflow

### Creating a Feature Branch

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make your changes
# ... edit code ...

# Run tests
pytest tests/ -v

# Run linting
black src/ tests/
ruff check src/ tests/
mypy src/
```

### Committing Changes

```bash
# Stage changes
git add .

# Commit with descriptive message
git commit -m "feat: add your feature

Description of what was done and why.
"

# Push to remote
git push origin feature/your-feature-name
```

### Creating a Pull Request

1. Go to GitHub and create a PR from your feature branch
2. Fill in PR template with description and testing notes
3. CI/CD pipeline will run automatically
4. Address any feedback from code review
5. Merge when approved

## Testing

### Run All Tests

```bash
pytest tests/ -v --cov=src
```

### Run Specific Test File

```bash
pytest tests/unit/test_chunking.py -v
```

### Run with Coverage Report

```bash
pytest tests/ --cov=src --cov-report=html
# Open htmlcov/index.html in browser
```

### Integration Tests

```bash
pytest tests/integration/ -v
```

## Code Quality

### Format Code

```bash
black src/ tests/
```

### Check Linting

```bash
ruff check src/ tests/
```

### Type Checking

```bash
mypy src/
```

### Run All Quality Checks

```bash
./scripts/quality_check.sh
```

## Data and Ingestion

### Ingest Documentation

```bash
# Ingest Rust documentation
python scripts/ingest.py --frameworks rust

# Ingest Python documentation
python scripts/ingest.py --frameworks python

# Ingest both
python scripts/ingest.py --frameworks rust python

# Verbose output
python scripts/ingest.py --frameworks rust python --verbose

# Custom output directory
python scripts/ingest.py --output-dir custom_data/processed
```

### Processed Data Location

```
data/processed/
├── rust_chunks.jsonl
├── python_chunks.jsonl
└── ingestion_summary.json
```

## Docker Development

### Start Services

```bash
docker-compose up -d
```

### View Logs

```bash
docker-compose logs -f [service_name]
# e.g., docker-compose logs -f api
```

### Stop Services

```bash
docker-compose down
```

### Reset Everything

```bash
docker-compose down -v
docker-compose up -d
```

## Documentation

### Update Architecture Documentation

Edit `docs/ARCHITECTURE.md` with changes to system design.

### Update API Documentation

API documentation is auto-generated from FastAPI docstrings. Update endpoint docstrings to reflect API changes.

### Write a Blog Post

Create a new markdown file in `claudedocs/` directory:

```markdown
# [Title]

Date: YYYY-MM-DD

[Content]
```

## Common Issues

### Out of Memory

```bash
# Reduce embedding batch size in .env
EMBEDDING_BATCH_SIZE=16

# Restart services
docker-compose restart api
```

### Qdrant Connection Error

```bash
# Check if Qdrant is running
curl http://localhost:6333/health

# Restart Qdrant
docker-compose restart qdrant
```

### Port Already in Use

```bash
# Find process using port (example: 8000)
lsof -i :8000

# Kill process
kill -9 [PID]
```

## Performance Profiling

### Profile Ingestion

```python
import cProfile
import pstats
from src.ingestion.pipeline import IngestionPipeline

profiler = cProfile.Profile()
profiler.enable()

pipeline = IngestionPipeline()
pipeline.ingest_framework("rust")

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)
```

### Memory Profiling

```bash
pip install memory-profiler

python -m memory_profiler scripts/ingest.py --frameworks rust
```

## Release Checklist

- [ ] All tests passing
- [ ] Test coverage >85%
- [ ] Code linted (black, ruff, mypy)
- [ ] Documentation updated
- [ ] CHANGELOG updated
- [ ] Version bumped
- [ ] Tag created and pushed

## Getting Help

- Check existing issues on GitHub
- Read architecture documentation
- Review existing tests for examples
- Open an issue with detailed description
