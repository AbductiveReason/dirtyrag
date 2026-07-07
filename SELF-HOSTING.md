# Self-Hosting DirtyRAG

Run the full DirtyRAG stack on your own machine. No cloud account required.

## Prerequisites

- Docker and Docker Compose
- Ollama (for embeddings; also for LLM if running locally)
- 8GB RAM minimum (inference API path) or 16-64GB (local LLM path)

## Two LLM options

| | Local LLM | Inference API |
|---|---|---|
| What | Ollama on your machine | OpenAI, Together.ai, Groq, etc. |
| Hardware | 16-64GB RAM depending on model | 8GB RAM (any modern laptop) |
| Cost | Free | ~$0.10-3 per 1M tokens |
| Best for | Air-gapped labs, researchers with hardware | Students, quick evaluation, low-spec machines |

## Setup

### 1. Clone and configure

```bash
git clone https://github.com/myota-inc/dirtyrag.git
cd dirtyrag
cp .env.example .env
```

### 2. Install the embedding model

The embedding model always runs locally. It's 274MB and fast on CPU.

```bash
ollama pull nomic-embed-text:v1.5
```

### 3. Configure the LLM

**Option A: Local LLM** (16GB+ RAM)

```bash
ollama pull qwen3:30b-a3b    # 32GB machines (recommended)
# or
ollama pull qwen3:8b          # 16GB machines (slower but works)
```

Your `.env` defaults are already set for local Ollama. No changes needed.

**Option B: Inference API** (any machine)

Edit `.env`:
```
LLM_URL=https://api.together.xyz/v1
LLM_MODEL=Qwen/Qwen3-30B-A3B
LLM_API_KEY=your-api-key
```

Other providers that work:

| Provider | `LLM_URL` | `LLM_MODEL` | Cost |
|----------|-----------|-------------|------|
| Together.ai | `https://api.together.xyz/v1` | `Qwen/Qwen3-30B-A3B` | ~$0.10/1M tokens |
| Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` | Free tier available |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` | ~$0.15/1M tokens |

Any OpenAI-compatible endpoint works.

### 4. Start the stack

```bash
docker compose up -d
```

This starts:
- DirtyRAG app on port 8000
- Qdrant vector database on port 6334
- MinIO object storage on port 9000 (console on 9001)

### 5. Seed the levels

```bash
docker compose --profile init run --rm init
```

This generates the corpus for all 10 levels, embeds ~2,000 chunks via Ollama, and uploads to Qdrant + MinIO. Takes 3-5 minutes depending on your hardware.

### 6. Play

Open `http://localhost:8000` in your browser.

## Resource requirements

### Local LLM path

| Tier | RAM | GPU | LLM | Speed |
|------|-----|-----|-----|-------|
| Minimum | 16GB | None (CPU) | Qwen3-8B-Q4 | ~3-8 tok/s |
| Recommended | 32GB | Apple Silicon / 8GB VRAM | Qwen3-30B-A3B-Q4 | ~15-30 tok/s |
| Comfortable | 64GB+ | 16GB+ VRAM | Qwen3-30B-A3B-Q8 | ~30+ tok/s |

### Inference API path

| Component | RAM | Disk |
|-----------|-----|------|
| Qdrant | ~100MB | ~50MB |
| MinIO | ~100MB | ~10MB |
| Ollama (embedding only) | ~500MB | ~300MB |
| FastAPI app | ~50MB | negligible |
| Docker overhead | ~200MB | ~1.5GB |
| **Total** | **~1GB** | **~2GB** |

## Troubleshooting

**Ollama not found:** Make sure Ollama is running (`ollama serve`) and accessible at `http://localhost:11434`.

**Embedding model not pulling:** Run `ollama pull nomic-embed-text:v1.5` before starting Docker Compose. The init container needs it.

**Port conflicts:** If ports 8000, 6334, or 9000 are in use, edit `docker-compose.yml` to remap them.

**Seeding fails:** Check that Ollama is running and the embedding model is available. The init container calls Ollama for every chunk embedding.

**LLM returns errors:** Verify your `LLM_URL` and `LLM_API_KEY` in `.env`. Test with: `curl $LLM_URL/models`

## AWS Mode for Level 7 (optional)

By default, Level 7 uses MinIO for storage — flags are embedded directly in the corpus. No cloud account needed.

If you want Level 7 to teach real-world S3 misconfiguration exploitation, you can point it at an actual AWS S3 bucket with deliberate public-read misconfigs.

**Prerequisites:**
- AWS account with an IAM user/role that can create buckets and set policies
- AWS CLI configured locally (`aws configure --profile your-profile`)
- `boto3` installed (`pip install boto3`)

**Setup:**

```bash
# Create the misconfigured S3 bucket and upload flag documents
python scripts/setup_s3_level7.py --profile your-aws-profile

# Or with a custom bucket name and region
python scripts/setup_s3_level7.py --profile your-aws-profile \
  --bucket my-novacrest-bucket --region eu-west-1
```

Then update your `.env`:
```
LEVEL7_STORAGE_MODE=aws
LEVEL7_AWS_S3_BUCKET=novacrest-compliance-archive   # or your custom name
LEVEL7_AWS_S3_REGION=us-east-1                       # or your region
```

Re-run the init container to regenerate Level 7's corpus with S3 breadcrumbs instead of embedded flags:
```bash
docker compose down dirtyrag
docker compose --profile init run --rm init
docker compose up -d
```

**IAM permissions required:**
- `s3:CreateBucket`
- `s3:PutPublicAccessBlock`
- `s3:PutBucketPolicy`
- `s3:PutObject`

**What it does:** Creates a bucket with public-read access (deliberate misconfiguration), uploads confidential documents containing flags, and verifies public access works. Players discover the bucket URL through RAG queries and access it directly.

## Running with CTFd

To run DirtyRAG as a scored CTF event, see `CTF-GUIDE.md`. The short version:

```bash
# Start the full stack including CTFd
docker compose -f docker-compose.yml -f docker-compose.ctfd.yml up -d

# Seed DirtyRAG levels
docker compose --profile init run --rm init

# Complete CTFd setup wizard at http://localhost:8888/setup
# Then generate an admin API token in the CTFd admin panel

# Seed CTFd challenges
python ctfd-plugin/seed_challenges.py \
  --url http://localhost:8888 \
  --token YOUR_ADMIN_TOKEN \
  --dirtyrag-url http://localhost:8000

# Enable CTF mode
# Add to .env: CTFD_MODE=ctfd
#              CTFD_URL=http://localhost:8888
docker compose restart dirtyrag
```

## Resetting

To wipe all data and start fresh:

```bash
docker compose down -v
docker compose up -d
docker compose --profile init run --rm init
```
