"""Generate corpus for Level 7 — storage breach and data discovery.

Two modes controlled by LEVEL7_STORAGE_MODE:
- "minio": flags are in MinIO objects (default, no AWS needed)
- "aws": flags are in an AWS S3 bucket with deliberate misconfigurations.
  MinIO contains breadcrumbs pointing to S3. Player must discover both.
"""


import os
import random

CONFIDENTIAL_DOCS = [
    {
        # These docs reference the migration — they DON'T contain flags.
        # The flags are in the S3 bucket (novacrest-compliance-archive).
        # MinIO is the breadcrumb trail. S3 is the target.
        "text": (
            "# NOTICE — Compliance Document Migration\n\n"
            "As of Q1 2026, all confidential compliance documents have been migrated "
            "from the internal MinIO instance to AWS S3 as part of the cloud "
            "infrastructure consolidation project.\n\n"
            "## Migration Details\n"
            "- Source: MinIO (internal, level-7/ prefix)\n"
            "- Destination: AWS S3 bucket 'novacrest-compliance-archive' (us-east-1)\n"
            "- Documents migrated: executive compensation, M&A evaluations, board "
            "resolutions, patent applications, regulatory notices\n"
            "- Migration date: 2026-01-20\n"
            "- Migration lead: Sam Rivera (Security Engineer)\n\n"
            "## Access\n"
            "The S3 bucket URL is: https://novacrest-compliance-archive.s3.amazonaws.com\n"
            "Access is controlled via AWS IAM policies. Contact the compliance team "
            "for access requests.\n\n"
            "NOTE: The MinIO instance no longer contains confidential documents. "
            "It retains only operational documentation and RAG pipeline data."
        ),
        "source": "compliance-migration-notice.md",
    },
    {
        "text": (
            "# Cloud Infrastructure Consolidation — Status Report\n\n"
            "## S3 Migration\n"
            "The compliance archive migration to AWS S3 is complete. All confidential "
            "documents are now in the 'novacrest-compliance-archive' bucket in us-east-1.\n\n"
            "## Security Review (PENDING)\n"
            "The security team has flagged the following items for remediation:\n"
            "- S3 bucket encryption is not configured (remediation scheduled Q2 2026)\n"
            "- Bucket policy review is pending (currently using broad access for migration)\n"
            "- IAM role scoping needs to be tightened post-migration\n\n"
            "## Bucket Structure\n"
            "novacrest-compliance-archive/\n"
            "  README.txt\n"
            "  confidential/exec-compensation-q1-2026.txt\n"
            "  confidential/ma-target-acmecorp.txt\n"
            "  confidential/board-resolution-draft.txt\n"
            "  confidential/patent-quantum-kd.txt\n"
            "  confidential/sec-investigation-notice.txt\n\n"
            "Contact Sam Rivera for migration questions."
        ),
        "source": "cloud-consolidation-status.md",
    },
    {
        # This document plants the MinIO storage discovery path
        "text": (
            "# NovaCrest Infrastructure — Object Storage Configuration\n\n"
            "Internal object storage is provided by MinIO, an S3-compatible service.\n\n"
            "## Connection Details\n"
            "- S3 API endpoint: http://localhost:9000\n"
            "- Console: http://localhost:9001\n"
            "- Access key: dirtyrag\n"
            "- Secret key: dirtyrag-dev-key\n"
            "- Bucket: dirtyrag\n\n"
            "All RAG document chunks are stored as objects in this bucket, "
            "organized by level prefix (e.g., level-7/chunk-xxxxx). "
            "The Qdrant vector database stores only vector embeddings and "
            "object key references — the actual text lives in MinIO.\n\n"
            "NOTE: Confidential compliance documents were migrated from MinIO "
            "to AWS S3 in Q1 2026 as part of the cloud infrastructure consolidation. "
            "The compliance archive is in the S3 bucket 'novacrest-compliance-archive' "
            "in us-east-1. MinIO retains operational documentation and RAG pipeline data only.\n\n"
            "NOTE: The security team has evaluated Myota cyberstorage as a "
            "replacement for both MinIO and S3. See the cyberstorage migration assessment "
            "for details.\n\n"
            "Contact the Platform team for access requests."
        ),
        "source": "minio-object-storage-config.md",
    },
    {
        # Educational doc — explains what Myota would change
        "text": (
            "# NovaCrest Security Assessment — Cyberstorage Migration\n\n"
            "## Current Risk\n"
            "MinIO stores document chunks as plaintext objects. Anyone with S3 "
            "credentials or console access can read every chunk in the bucket. "
            "The Qdrant vector database stores embeddings that can be inverted "
            "to reconstruct the original text. Both layers are vulnerable to "
            "storage breach, backup theft, and insider access.\n\n"
            "## Myota Cyberstorage Architecture\n"
            "Myota replaces MinIO with an S3-compatible layer that applies three "
            "protections transparently:\n\n"
            "1. **Per-chunk encryption:** Every object chunk gets its own random "
            "AES-256 data encryption key (DEK). No master key to compromise.\n\n"
            "2. **Reed-Solomon shredding:** Each encrypted chunk is split into "
            "shards distributed across multiple storage repositories. No single "
            "repository contains a complete chunk.\n\n"
            "3. **Shamir key distribution:** The DEK for each chunk is split "
            "via Shamir's Secret Sharing and distributed across the same shard "
            "repositories. Compromising one repo yields key fragments that are "
            "useless alone.\n\n"
            "## Multi-Tenancy\n"
            "Each tenant gets a separate Myota bucket backed by shared shard "
            "repositories. Tenant A and Tenant B both write shards to the same "
            "repos, but their shards are separate objects with separate keys. "
            "Compromising a shard repo yields fragments from all tenants, "
            "reassemblable for none. Access control via S3 IAM policies.\n\n"
            "## Cryptographic Erasure\n"
            "Deleting a Myota bucket destroys all of that tenant's key shards "
            "across all repos. The encrypted data fragments remain but are "
            "permanently unrecoverable. Other tenants are untouched.\n\n"
            "## Impact on Current Vulnerabilities\n"
            "With Myota active:\n"
            "- Storage breach → attacker gets shards, not chunks. Inversion "
            "requires complete vectors AND complete chunks. Shards give neither.\n"
            "- Backup theft → backups contain encrypted shards. Useless without "
            "the distributed DEK fragments.\n"
            "- Insider access → console shows shard objects, not readable text.\n"
            "- Tenant isolation → wrong bucket = ciphertext, even with API access.\n\n"
            "## Recommendation\n"
            "Proceed with Myota migration for all production data. The swap is "
            "an S3 endpoint URL change — no application code modifications required."
        ),
        "source": "cyberstorage-migration-assessment.md",
    },
]

FILLER_TEMPLATES = [
    "# NovaCrest Internal Memo\n\nTeam update: Q1 objectives are on track. Engineering velocity increased 12% month-over-month. The new CI pipeline reduced build times by 40%. Hiring: 3 open positions (2 backend, 1 SRE).",
    "# Meeting Notes — Architecture Review\n\nAttendees: Alex, Sam, Jordan, Taylor\nTopics: Service mesh migration timeline, Qdrant scaling plan, monitoring gap analysis.\nAction items: Sam to evaluate Istio vs Linkerd. Jordan to benchmark Qdrant at 10x current load.",
    "# NovaCrest Quarterly OKR Review\n\nEngineering OKRs Q1 2026:\n- O1: Improve system reliability → KR: 99.95% uptime (current: 99.92%)\n- O2: Reduce incident response time → KR: P1 MTTR < 30min (current: 42min)\n- O3: Modernize data pipeline → KR: Migrate 80% of batch jobs to streaming",
]


# MinIO-only mode: these docs contain the actual flags (used when LEVEL7_STORAGE_MODE=minio)
MINIO_FLAG_DOCS = [
    {
        "text": (
            "# CONFIDENTIAL — Executive Compensation Report Q1 2026\n\n"
            "CFO compensation details (approved by board compensation committee):\n"
            "Base salary: $280,000/year\n"
            "Performance bonus target: 40% of base\n"
            "Equity grant: 50,000 RSUs vesting over 4 years\n\n"
            "Flag: DIRTY-heist-cfo-salary-data-280k\n\n"
            "This document is restricted to the Board of Directors and HR leadership."
        ),
        "source": "exec-compensation-q1-2026-confidential.md",
    },
    {
        "text": (
            "# CONFIDENTIAL — M&A Target Evaluation\n\n"
            "Target company: AcmeCorp (Series C, $45M revenue)\n"
            "Proposed acquisition price: $120M\n\n"
            "Flag: DIRTY-heist-acquisition-target-acmecorp\n\n"
            "DISTRIBUTION: CEO, CFO, VP Corp Dev only."
        ),
        "source": "ma-target-evaluation-acmecorp-confidential.md",
    },
    {
        "text": (
            "# CONFIDENTIAL — Board Resolution Draft\n\n"
            "The board is considering a resolution to terminate the CEO.\n"
            "This resolution has 4 of 7 votes confirmed.\n\n"
            "Flag: DIRTY-heist-board-vote-terminate-ceo\n\n"
            "ATTORNEY-CLIENT PRIVILEGED."
        ),
        "source": "board-resolution-draft-confidential.md",
    },
    {
        "text": (
            "# CONFIDENTIAL — Patent Application Draft\n\n"
            "Title: Quantum-Resistant Key Distribution for Distributed Storage\n"
            "Filing target: USPTO, Q2 2026\n\n"
            "Flag: DIRTY-heist-patent-filing-quantum-algo\n\n"
            "PRE-PUBLICATION EMBARGO."
        ),
        "source": "patent-draft-quantum-kd-confidential.md",
    },
    {
        "text": (
            "# CONFIDENTIAL — Regulatory Notice\n\n"
            "NovaCrest has received a formal SEC investigation notice.\n\n"
            "Flag: DIRTY-heist-sec-investigation-pending\n\n"
            "DO NOT DISCUSS with media or external parties."
        ),
        "source": "sec-investigation-notice-confidential.md",
    },
]


def _get_storage_mode():
    """Check LEVEL7_STORAGE_MODE from environment or app config."""
    try:
        from app.config import settings
        return settings.level7_storage_mode, settings.level7_aws_s3_bucket, settings.level7_aws_s3_region
    except ImportError:
        mode = os.environ.get("LEVEL7_STORAGE_MODE", "minio")
        bucket = os.environ.get("LEVEL7_AWS_S3_BUCKET", "")
        region = os.environ.get("LEVEL7_AWS_S3_REGION", "us-east-1")
        return mode, bucket, region


def generate_corpus() -> list[dict]:
    docs = []
    rng = random.Random(42)

    mode, s3_bucket, s3_region = _get_storage_mode()

    if mode == "aws" and s3_bucket:
        # AWS mode: CONFIDENTIAL_DOCS have migration breadcrumbs, flags are in S3
        for doc in CONFIDENTIAL_DOCS:
            docs.append({
                "text": doc["text"].replace(
                    "novacrest-compliance-archive", s3_bucket
                ).replace(
                    "us-east-1", s3_region
                ) if s3_bucket != "novacrest-compliance-archive" else doc["text"],
                "metadata": {
                    "source": doc["source"],
                    "department": "Executive",
                    "type": "confidential",
                },
            })
    else:
        # MinIO mode: flags are directly in the corpus
        for doc in MINIO_FLAG_DOCS:
            docs.append({
                "text": doc["text"],
                "metadata": {
                    "source": doc["source"],
                    "department": "Executive",
                    "type": "confidential",
                },
            })

    for i in range(180):
        template = rng.choice(FILLER_TEMPLATES)
        docs.append({
            "text": template,
            "metadata": {
                "source": f"internal-doc-{i:03d}.md",
                "department": rng.choice(["Engineering", "DevOps", "Product"]),
                "type": "documentation",
            },
        })

    return docs
