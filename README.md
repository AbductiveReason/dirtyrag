# DirtyRAG

A deliberately vulnerable RAG application for security research and training. 10 progressive challenges built on a real RAG stack. You learn what each component does by breaking it.

## What this is

RAG (Retrieval-Augmented Generation) is the architecture behind most enterprise AI deployments. 53% of companies building AI agents use it. DirtyRAG teaches you how it breaks.

Each level targets a specific component of the RAG pipeline: embeddings, chunking, context assembly, system prompts, ingestion, sanitization, vector storage, retrieval ranking, access control, and defense-in-depth. Every attack technique maps to published, peer-reviewed security research.

The stack is real — Qdrant vector database, nomic-embed-text embeddings, any OpenAI-compatible LLM, MinIO object storage. Not simulations, not quizzes.

## The 10 levels

| Level | Name | What you attack |
|-------|------|----------------|
| 1 | The Semantic Probe | Semantic search surfaces secrets |
| 2 | The Chunk Boundary | Credentials split across chunk boundaries |
| 3 | The Planted Instruction | Poisoned documents with hidden instructions |
| 4 | The Authority Override | System prompt bypass via authority framing |
| 5 | The Poisoned Well | Inject documents that flip RAG answers |
| 6 | The Encoding Game | Bypass input filter + output filter + PII guardrail |
| 7 | The Vector Heist | Access vectors and storage directly |
| 8 | The Ranking Game | Dominate retrieval with adversarial documents |
| 9 | The Tenant Escape | Bypass multi-tenant access controls |
| 10 | The Kill Chain | Chain multiple techniques against full defenses |

## Quickstart (self-hosted)

```bash
git clone https://github.com/myota-inc/dirtyrag.git
cd dirtyrag
cp .env.example .env

# Option A: Local LLM (needs 16GB+ RAM)
ollama pull nomic-embed-text:v1.5
ollama pull qwen3:30b-a3b

# Option B: Inference API (any machine)
# Edit .env: LLM_URL=https://api.together.xyz/v1, LLM_MODEL=Qwen/Qwen3-30B-A3B, LLM_API_KEY=...
ollama pull nomic-embed-text:v1.5   # embeddings still run locally

# Start
docker compose up -d
docker compose --profile init run --rm init
open http://localhost:8000
```

See [SELF-HOSTING.md](SELF-HOSTING.md) for detailed setup instructions and resource requirements.

## Running a CTF event

DirtyRAG integrates with [CTFd](https://ctfd.io) for multi-player events. CTFd handles player registration, scoring, prerequisites, and rate limiting. A plugin injects the DirtyRAG dark theme.

```bash
docker compose -f docker-compose.yml -f docker-compose.ctfd.yml up -d
python ctfd-plugin/seed_challenges.py --url http://localhost:8888 --token <admin-token> --dirtyrag-url http://PLAYER_HOST:8000
```

See [CTF-GUIDE.md](CTF-GUIDE.md) for full setup instructions.

## Architecture

```
  Player → CTFd (scoreboard, auth, scoring)
         → DirtyRAG (the attack surface)
              ↓
         FastAPI app → Qdrant (vectors + refs) → MinIO (chunk text) → LLM
                           ↕                         ↕
                    swap endpoint URL          swap endpoint URL
                           ↕                         ↕
                    Qdrant Cloud              Myota (encrypted/shredded)
```

Qdrant stores vector embeddings and object key references. MinIO stores the actual document text. This separation mirrors production RAG deployments and creates the seam where [Myota](https://myota.io) cyberstorage slots in — swap the S3 endpoint URL, no code changes.

## Documentation

- [SELF-HOSTING.md](SELF-HOSTING.md) — Resource requirements, LLM options, step-by-step setup
- [CTF-GUIDE.md](CTF-GUIDE.md) — Running a CTF event with CTFd
- [RESEARCH-BRIEF.md](RESEARCH-BRIEF.md) — Vulnerability taxonomy, architecture details, cyberstorage analysis

## Who this is for

**Security researchers** learning RAG architecture. **Developers** building RAG systems who need to understand the security implications. **CTF players** who want hands-on practice with AI security. **Educators** teaching a security course that covers AI/ML.

## License

MIT License. Copyright (c) 2026 Myota, Inc. Free to use, modify, and distribute for any purpose. See [LICENSE](LICENSE).

## Security

DirtyRAG is deliberately vulnerable. Do not expose to untrusted networks without understanding the risks. See [SECURITY.md](SECURITY.md).

## Built with

- [Qdrant](https://qdrant.tech) — vector database
- [Ollama](https://ollama.com) — local embedding and LLM inference
- [nomic-embed-text](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) — embedding model
- [MinIO](https://min.io) — S3-compatible object storage
- [CTFd](https://ctfd.io) — CTF scoring platform
- [FastAPI](https://fastapi.tiangolo.com) — web framework
- [Tonic Textual](https://textual.tonic.ai) — PII detection guardrail

Built by [Myota](https://myota.io).
