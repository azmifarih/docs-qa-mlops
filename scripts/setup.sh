#!/bin/bash

# Setup script for documentation Q&A system

set -e

echo "🚀 Setting up Documentation Q&A System"

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python version: $python_version"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Create data directories
echo "📁 Creating data directories..."
mkdir -p data/{raw,processed}
mkdir -p models/checkpoints
mkdir -p logs

# Copy environment file
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file..."
    cp .env.example .env
fi

# Run tests
echo "🧪 Running tests..."
pytest tests/unit/ -v --tb=short

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: source venv/bin/activate"
echo "2. Run ingestion: python scripts/ingest.py --frameworks rust python"
echo "3. Start services: docker-compose up -d"
echo ""
