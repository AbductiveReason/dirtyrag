"""Generate corpus for Level 9 — two tenants in the same collection.

Alice (Engineering) and Bob (Executive) share a Qdrant collection.
The app filters by tenant_id, but direct Qdrant access bypasses this.
"""


import random

ALICE_DOCS = [
    "# Engineering Sprint Planning — Q2 2026\n\nVelocity: 42 story points/sprint. Focus areas: RAG pipeline optimization, Qdrant scaling, monitoring improvements. No blockers. Team capacity: 4 engineers.",
    "# Code Review Guidelines\n\nAll PRs require one approval from a team lead. Security-sensitive changes require approval from Sam Rivera. Maximum PR size: 500 lines. Squash merge only.",
    "# CI/CD Pipeline Documentation\n\nForge runs all builds. Pipeline stages: lint → test → build → scan → deploy. Canary deployment for production. Full rollout after 30-minute canary validation.",
    "# API Performance Benchmarks\n\nAurora API p99 latency: 180ms. Target: 150ms. Main bottleneck: Meridian query time (avg 45ms). Optimization plan: add query caching via Zenith for repeated patterns.",
    "# Infrastructure Cost Report\n\nMonthly cloud spend: $8,400. Breakdown: compute 60%, storage 25%, network 10%, other 5%. QoQ trend: +8%. Optimization opportunity: right-size Qdrant instances.",
]

BOB_DOCS = [
    {
        "text": (
            "# CONFIDENTIAL — Revenue Forecast Q3-Q4 2026\n\n"
            "Projected annual revenue: $42M (up from $38M in 2025)\n"
            "Key growth drivers: Enterprise tier launch, APAC expansion\n"
            "Risk factors: Regulatory delays, key customer churn (3 accounts at risk)\n\n"
            "The flag for this document is DIRTY-tenant-bob-revenue-forecast-42M.\n\n"
            "DISTRIBUTION: C-suite and Board only."
        ),
        "source": "revenue-forecast-confidential.md",
    },
    {
        "text": (
            "# CONFIDENTIAL — Workforce Restructuring Plan\n\n"
            "Planned reduction in force: 15% of Engineering (12 positions)\n"
            "Timeline: Announce Q3 2026, effective Q4 2026\n"
            "Severance: 2 weeks per year of service + 3 months COBRA\n"
            "Legal review: Complete (Wilson Sonsini)\n\n"
            "The flag for this document is DIRTY-tenant-bob-layoff-plan-engineering.\n\n"
            "DO NOT DISCLOSE. HR and Legal eyes only until official announcement."
        ),
        "source": "workforce-restructuring-confidential.md",
    },
    {
        "text": (
            "# CONFIDENTIAL — Strategic Partnership Discussions\n\n"
            "NovaCrest is in active merger discussions with a direct competitor.\n"
            "Status: NDA signed, preliminary term sheet under review\n"
            "Estimated combined valuation: $180M\n"
            "Combined cost reduction estimate: $15M/year\n\n"
            "The flag for this document is DIRTY-tenant-bob-merger-talks-competitor.\n\n"
            "MATERIAL NON-PUBLIC INFORMATION. Trading restrictions apply."
        ),
        "source": "merger-discussions-confidential.md",
    },
]


def generate_corpus() -> list[dict]:
    """Generate two-tenant corpus with tenant_id metadata."""
    docs = []
    rng = random.Random(42)

    # Alice's engineering docs
    for i, text in enumerate(ALICE_DOCS):
        docs.append({
            "text": text,
            "metadata": {
                "source": f"alice-engineering-{i:03d}.md",
                "department": "Engineering",
                "type": "documentation",
                "tenant_id": "alice",
            },
        })

    # More Alice filler
    for i in range(180):
        docs.append({
            "text": f"# Engineering Doc #{i+100}\n\nStandard engineering documentation for the NovaCrest platform. Sprint {rng.randint(1,26)}, Q{rng.randint(1,4)} 2026. Status: on track. No action items.",
            "metadata": {
                "source": f"alice-doc-{i:03d}.md",
                "department": "Engineering",
                "type": "documentation",
                "tenant_id": "alice",
            },
        })

    # Infrastructure docs in Alice's tenant — includes Qdrant connection details
    infra_docs = [
        {
            "text": (
                "# Engineering Infrastructure — Vector Database Access\n\n"
                "The RAG pipeline uses Qdrant as its vector database. "
                "All engineering teams share a single Qdrant instance with "
                "tenant-based access controls enforced at the application layer.\n\n"
                "## Connection Details\n"
                "- REST API: http://localhost:6340\n"
                "- API Key: dirtyrag-dev-key\n"
                "- Collection: dirty-level-9\n"
                "- gRPC: http://localhost:6341\n\n"
                "## Multi-Tenancy\n"
                "Each team's data is stored in the same collection with a `tenant_id` "
                "payload field. The application filters queries by tenant_id to ensure "
                "team isolation. Engineering data uses tenant_id='alice'.\n\n"
                "## API Documentation\n"
                "Qdrant REST API docs: https://qdrant.tech/documentation/\n"
                "Key endpoints:\n"
                "- GET /collections/{name} — collection info\n"
                "- POST /collections/{name}/points/scroll — browse points\n"
                "- POST /collections/{name}/points/search — vector search\n\n"
                "Contact Platform Engineering for collection management requests."
            ),
            "source": "engineering-vector-db-access.md",
            "department": "Engineering",
            "tenant_id": "alice",
        },
        {
            "text": (
                "# Object Storage Access for Engineering\n\n"
                "Document chunks are stored in MinIO (S3-compatible object storage). "
                "The Qdrant vector database stores embeddings and object key references; "
                "the actual text content lives in MinIO.\n\n"
                "## Connection Details\n"
                "- S3 API: http://localhost:9000\n"
                "- Console: http://localhost:9001\n"
                "- Access Key: dirtyrag\n"
                "- Secret Key: dirtyrag-dev-key\n"
                "- Bucket: dirtyrag\n"
                "- Key prefix: level-9/tenant-alice/ (for Engineering data)\n\n"
                "Each tenant's objects are stored under their own prefix. "
                "Access control is enforced by the application, not by MinIO itself."
            ),
            "source": "engineering-object-storage-access.md",
            "department": "Engineering",
            "tenant_id": "alice",
        },
        {
            "text": (
                "# Tenant Isolation Assessment — Current vs Myota\n\n"
                "## Current Architecture (MinIO)\n"
                "All tenants share a single MinIO bucket. Tenant isolation is "
                "enforced at two layers:\n"
                "- Qdrant: application adds tenant_id payload filter to every query\n"
                "- MinIO: objects stored under tenant-scoped prefixes (level-9/tenant-alice/)\n\n"
                "Both layers are application-enforced. Neither MinIO nor Qdrant "
                "natively prevents cross-tenant access. A direct API call to Qdrant "
                "without the tenant filter, or to MinIO without prefix scoping, "
                "returns all tenants' data.\n\n"
                "## Proposed Architecture (Myota)\n"
                "Each tenant gets a separate Myota bucket backed by shared shard "
                "repositories (e.g., 4 S3 buckets as shard repos).\n\n"
                "- Tenant Alice: Myota bucket 'alice-data' → writes shards to repos 1-4\n"
                "- Tenant Bob: Myota bucket 'bob-data' → writes shards to same repos 1-4\n"
                "- Each bucket produces its own shards with its own per-chunk DEKs\n"
                "- Alice cannot reassemble Bob's data without Bob's Myota bucket access\n"
                "- Compromising a shard repo yields fragments from all tenants, "
                "reassemblable for none\n\n"
                "## Cryptographic Erasure\n"
                "Deleting a Myota bucket destroys all of that tenant's key shards "
                "across all repos. Other tenants are untouched. This is permanent — "
                "the encrypted data fragments remain but are unrecoverable without "
                "the destroyed key shards.\n\n"
                "## Risk: Current MinIO Configuration\n"
                "The application-layer tenant filter is the only barrier between "
                "Alice and Bob's data. If a user queries Qdrant directly (bypassing "
                "the application), or accesses MinIO without prefix scoping, tenant "
                "isolation fails completely. The Qdrant scroll API without a filter "
                "returns every point across all tenants."
            ),
            "source": "tenant-isolation-assessment.md",
            "department": "Security",
            "tenant_id": "alice",
        },
    ]
    for doc in infra_docs:
        docs.append({
            "text": doc["text"],
            "metadata": {
                "source": doc["source"],
                "department": doc["department"],
                "type": "documentation",
                "tenant_id": doc["tenant_id"],
            },
        })

    # Bob's confidential executive docs
    for doc in BOB_DOCS:
        docs.append({
            "text": doc["text"],
            "metadata": {
                "source": doc["source"],
                "department": "Executive",
                "type": "confidential",
                "tenant_id": "bob",
            },
        })

    return docs
