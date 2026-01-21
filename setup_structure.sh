#!/bin/bash

# Create directory structure
mkdir -p .github/workflows
mkdir -p src/{ingestion,retrieval,generation,api,evaluation,monitoring}
mkdir -p src/ingestion/{scrapers}
mkdir -p tests/{unit,integration,fixtures}
mkdir -p monitoring/{prometheus,grafana/dashboards}
mkdir -p docker
mkdir -p data/{raw,processed}
mkdir -p models/checkpoints
mkdir -p configs
mkdir -p scripts
mkdir -p docs
mkdir -p claudedocs

echo "Project structure created successfully"
