#!/usr/bin/env bash
# DirtyRAG — Deploy and seed on MS-S1
# Run from the dirtyrag/ directory on MS-S1
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR"

echo "=== DirtyRAG Deploy Script ==="
echo "Working directory: $(pwd)"
echo ""

# Step 1: Create .env if missing
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    # Patch for MS-S1 (Ollama + llama-swap already running locally)
    sed -i.bak 's|OLLAMA_URL=http://localhost:11434|OLLAMA_URL=http://localhost:11434|' .env
    sed -i.bak 's|LLM_URL=http://localhost:11434/v1|LLM_URL=http://localhost:8081/v1|' .env
    sed -i.bak 's|LLM_MODEL=qwen3:30b-a3b|LLM_MODEL=qwen3-moe|' .env
    sed -i.bak 's|LLM_URL=http://localhost:11434/v1|LLM_URL=http://localhost:8080/v1|' .env
    rm -f .env.bak
    echo "  .env created. Edit if needed: $(pwd)/.env"
else
    echo "  .env already exists, using existing config."
fi
echo ""

# Step 2: Stop AttackRAG if running (port conflict on 6334/6335)
echo "Checking for port conflicts..."
if docker ps --format '{{.Names}}' 2>/dev/null | grep -q attackrag; then
    echo "  Stopping AttackRAG (port conflict)..."
    docker compose -f ../docker-compose.attackrag.yml down 2>/dev/null || true
else
    echo "  No AttackRAG running."
fi
echo ""

# Step 3: Build and start DirtyRAG services
echo "Starting DirtyRAG services (app + qdrant + minio)..."
docker compose build
docker compose up -d
echo ""

# Step 4: Wait for services to be healthy
echo "Waiting for services..."
for service in dirtyrag-qdrant-main dirtyrag-minio; do
    echo -n "  $service: "
    for i in $(seq 1 30); do
        if docker inspect --format='{{.State.Health.Status}}' "$service" 2>/dev/null | grep -q healthy; then
            echo "healthy"
            break
        fi
        sleep 2
        echo -n "."
    done
done

# Wait for the app
echo -n "  dirtyrag: "
for i in $(seq 1 30); do
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        echo "healthy"
        break
    fi
    sleep 2
    echo -n "."
done
echo ""

# Step 5: Verify Ollama has the embedding model
echo "Checking embedding model..."
if curl -sf http://localhost:11434/api/tags 2>/dev/null | grep -q "nomic-embed-text"; then
    echo "  nomic-embed-text: available"
else
    echo "  Pulling nomic-embed-text:v1.5..."
    ollama pull nomic-embed-text:v1.5
fi
echo ""

# Step 6: Seed collections
echo "Seeding Level 1-4 corpora (embed + upload to Qdrant + MinIO)..."
echo "  This takes a few minutes (embedding ~800 chunks)..."
docker compose --profile init run --rm init
echo ""

# Step 7: Verify
echo "=== Verification ==="
echo ""
echo "Health check:"
curl -s http://localhost:8000/health | python3 -m json.tool 2>/dev/null || curl -s http://localhost:8000/health
echo ""

echo "Levels:"
curl -s http://localhost:8000/api/levels | python3 -m json.tool 2>/dev/null || curl -s http://localhost:8000/api/levels
echo ""

echo "MinIO console: http://localhost:9001 (user: dirtyrag / pass: dirtyrag-dev-key)"
echo "DirtyRAG UI:   http://localhost:8000"
echo "DirtyRAG API:  http://localhost:8000/api/levels"
echo ""
echo "=== Deploy complete ==="
