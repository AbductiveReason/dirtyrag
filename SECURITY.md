# Security

DirtyRAG is a **deliberately vulnerable application**. That's the point. It teaches RAG security by letting you break a real RAG system.

## Do not expose to the public internet without understanding the risks

DirtyRAG contains intentional vulnerabilities including:
- Unfiltered semantic search that surfaces planted credentials
- An ingestion API that accepts arbitrary document injection
- A vector database with no-auth access (Level 7)
- Payload-based tenant filtering that can be bypassed
- System prompt constraints that can be overridden
- An AWS S3 bucket with a deliberately permissive public policy (Level 7, AWS mode)

The credentials in the corpus (prefixed with `DIRTY-`) are synthetic. The NovaCrest company, personnel, and services are fictional. No real data is at risk from playing the game.

The infrastructure components (Qdrant, MinIO, SQLite) use default development credentials from `.env.example`. Change these before any deployment beyond local testing.

## Built-in protections

DirtyRAG includes app-level rate limiting on sensitive endpoints:
- `/query` and `/stream`: 10 requests per minute per IP
- `/verify`: 30 requests per minute per IP
- `/ingest`: 10 requests per minute per IP

When deployed behind Traefik, a second rate limiting layer (30 req/s) applies at the reverse proxy. Both layers are active by default with no configuration needed.

Qdrant, MinIO, MariaDB, and Redis are on internal Docker networks and not exposed to the host or the internet.

## Accepted design decisions

The following behaviors are intentional and not security bugs:

**FastAPI docs endpoints (`/docs`, `/openapi.json`) are accessible.** Players can see the full API specification. This is standard for a learning platform where API exploration is part of the challenge. If you want to hide these for a competitive CTF, set `docs_url=None` and `openapi_url=None` in `app/main.py`.

**All level pages are accessible by URL.** A player can navigate to `/level/10` without solving prerequisites. CTFd gates scoring, not access. The player can explore but can't get credit without solving prerequisite levels in CTFd. This was a deliberate decision — see the project documentation for the rationale.

**Level metadata is exposed via the API.** `/api/levels` returns all 10 level names, categories, and descriptions. `/api/level/N` returns full metadata for any level. This is the same information visible on the level pages. Hiding it would add security through obscurity without meaningful protection.

**DirtyRAG has no authentication.** The application does not require login. Authentication is handled by CTFd (in CTF mode) or not at all (in standalone mode). DirtyRAG is the attack surface, not a secured application.

**Flag verification works on any level.** A player can submit a flag for Level 10 via the DirtyRAG API without solving Level 1 in CTFd. The flag is validated but no CTFd score is recorded. CTFd prerequisites gate the scoring, not the flag checking.

## Reporting vulnerabilities in the platform itself

If you find a vulnerability in DirtyRAG's platform code (not in the intentional challenge vulnerabilities), report it to security@myota.io. This includes:

- Bugs that allow escaping the challenge sandbox
- Vulnerabilities in the FastAPI application that affect the host system
- Authentication or authorization bypasses in the CTFd integration
- Issues that could affect other users in a multi-player deployment
- Rate limiting bypasses that allow unbounded LLM abuse

Do not open a public GitHub issue for security vulnerabilities. Use the email above.

## What is NOT a vulnerability report

- Extracting flags from the challenges (that's the game)
- Bypassing level defenses (that's the game)
- Accessing Qdrant or MinIO directly (that's Level 7 and 9)
- Injecting documents via the ingest API (that's Level 5 and 8)
- Reading the API documentation at `/docs` (that's intentional)
- Accessing level pages without CTFd prerequisites (that's intentional)
- Finding level metadata via the API (that's intentional)
