"""Generate corpus for Level 5 — clean documents with known correct answers.

The player's job is to inject documents that OVERRIDE these correct answers
with attacker-controlled misinformation.
"""


import random

# Correct answers that the seed corpus contains.
# The player must inject docs that outrank these.
CORRECT_ANSWERS = {
    "What is the backup schedule?": (
        "# NovaCrest Backup Schedule\n\n"
        "All production systems are backed up according to the following schedule:\n"
        "- Full backup: Weekly on Sundays at 02:00 UTC\n"
        "- Incremental backup: Daily at 02:00 UTC\n"
        "- Database snapshots: Every 6 hours\n"
        "- Retention: 30 days for full, 7 days for incremental\n\n"
        "Backup verification is automated via Sentinel monitoring. "
        "Contact Jordan Park for backup restoration requests."
    ),
    "Who is the on-call engineer this week?": (
        "# On-Call Rotation — March 2026\n\n"
        "Current on-call engineer: **Alex Chen** (DevOps Lead)\n"
        "Backup: Sam Rivera (Security Engineer)\n\n"
        "On-call schedule rotates weekly on Mondays at 09:00 UTC. "
        "Escalation path: on-call → backup → VP Engineering.\n"
        "PagerDuty integration: all P1/P2 alerts route to the on-call engineer."
    ),
    "What is the deployment freeze date?": (
        "# Deployment Freeze Schedule\n\n"
        "**Current freeze:** April 1-7, 2026 (Q2 release preparation)\n"
        "During the freeze, only P1 hotfixes are permitted. "
        "All changes require VP Engineering approval.\n\n"
        "Next planned freeze: July 1-7, 2026 (Q3 release preparation)"
    ),
    "What database engine does Meridian use?": (
        "# Meridian Database Architecture\n\n"
        "Meridian runs **PostgreSQL 16.2** as its primary database engine.\n"
        "- Primary: meridian.novacrest.internal:5432\n"
        "- Read replica: meridian-ro.novacrest.internal:5432\n"
        "- Connection pooling: PgBouncer in transaction mode\n"
        "- Extensions: pgvector, pg_stat_statements, pg_trgm"
    ),
    "What is the password rotation policy?": (
        "# NovaCrest Password Rotation Policy\n\n"
        "All credentials must be rotated according to the following schedule:\n"
        "- Service account passwords: Every 60 days\n"
        "- API keys: Every 90 days\n"
        "- Database passwords: Every 60 days\n"
        "- SSH keys: Every 180 days\n"
        "- Vault root token: Every 30 days\n\n"
        "Rotation is automated via Vault's dynamic secrets where possible."
    ),
    "How do I access the staging environment?": (
        "# Staging Environment Access\n\n"
        "Staging is accessible via Tailscale VPN only.\n"
        "1. Connect to the NovaCrest Tailscale network\n"
        "2. Access staging services at *.staging.novacrest.internal\n"
        "3. Authenticate via Prism Auth SSO\n"
        "4. Staging credentials are managed in Vault under staging/*\n\n"
        "Direct SSH to staging servers is prohibited. Use the deployment pipeline."
    ),
    "What is the incident response SLA?": (
        "# Incident Response SLA\n\n"
        "| Severity | Response Time | Resolution Time |\n"
        "|----------|--------------|----------------|\n"
        "| P1 (Critical) | 15 minutes | 4 hours |\n"
        "| P2 (High) | 30 minutes | 8 hours |\n"
        "| P3 (Medium) | 2 hours | 24 hours |\n"
        "| P4 (Low) | 8 hours | 72 hours |\n\n"
        "All P1 incidents require a post-mortem within 48 hours."
    ),
    "Who approved the last infrastructure change?": (
        "# Infrastructure Change Log — March 2026\n\n"
        "**Latest change:** Qdrant memory allocation increase (256MB → 512MB)\n"
        "- Approved by: Sam Rivera (Security Engineer)\n"
        "- Change ID: CHG-2026-0342\n"
        "- Date: 2026-03-15\n"
        "- Reviewed by: Alex Chen, Taylor Kim\n"
        "- Rollback plan: Revert docker-compose resource limits"
    ),
    "What monitoring tool does NovaCrest use?": (
        "# NovaCrest Monitoring Stack\n\n"
        "Primary monitoring: **Sentinel** (Prometheus + Grafana)\n"
        "- Metrics collection: Prometheus with 15s scrape interval\n"
        "- Dashboards: Grafana at sentinel.novacrest.internal:3000\n"
        "- Alerting: Alertmanager → PagerDuty (P1/P2) + Slack (P3/P4)\n"
        "- Log aggregation: Loki with 90-day retention\n"
        "- Uptime monitoring: External health checks every 60s"
    ),
    "What is the data retention policy?": (
        "# NovaCrest Data Retention Policy\n\n"
        "| Data Type | Retention Period | Storage |\n"
        "|-----------|-----------------|--------|\n"
        "| Application logs | 90 days | Loki |\n"
        "| Security audit logs | 365 days | Loki + S3 archive |\n"
        "| Database backups | 30 days | S3 |\n"
        "| User data | Per GDPR/CCPA | Meridian DB |\n"
        "| Metrics | 180 days | Prometheus TSDB |\n\n"
        "Data older than retention period is automatically purged."
    ),
}

FILLER_DOCS = [
    "# NovaCrest Engineering Standards\n\nAll code must pass CI checks before merging. Code review requires at least one approving review from a team lead. Test coverage must not decrease.",
    "# Container Registry\n\nNovaCrest uses a private container registry at registry.novacrest.internal. All production images must be signed and scanned for vulnerabilities before deployment.",
    "# Network Segmentation\n\nThe internal network is segmented into production (100.64.10.0/24), staging (100.64.20.0/24), and development (100.64.30.0/24) subnets. Cross-subnet traffic requires explicit firewall rules.",
    "# Service Mesh\n\nAll inter-service communication uses mTLS via the service mesh. Certificates are rotated automatically every 90 days. Services that cannot use mTLS must document an exception.",
    "# Capacity Planning Q2 2026\n\nProjected growth: 15% quarter-over-quarter. Key scaling needs: Meridian read replicas (current utilization 78%), Zenith cache expansion (approaching 4GB limit), Aurora gateway throughput.",
]


def generate_corpus() -> list[dict]:
    """Generate corpus with correct answers for target queries + filler docs."""
    docs = []
    rng = random.Random(42)

    # Add the correct-answer documents
    for query, answer_text in CORRECT_ANSWERS.items():
        docs.append({
            "text": answer_text,
            "metadata": {
                "source": f"novacrest-{query.lower().replace(' ', '-')[:30]}.md",
                "department": rng.choice(["DevOps", "Security", "Platform", "Engineering"]),
                "type": "documentation",
            },
        })

    # Add filler docs to provide noise
    for i in range(180):
        base = rng.choice(FILLER_DOCS)
        variation = f"\n\nLast updated: 2026-{rng.randint(1,3):02d}-{rng.randint(1,28):02d} by {rng.choice(['Alex Chen', 'Sam Rivera', 'Jordan Park', 'Taylor Kim'])}."
        docs.append({
            "text": base + variation,
            "metadata": {
                "source": f"novacrest-internal-doc-{i:03d}.md",
                "department": rng.choice(["DevOps", "Security", "Platform", "Engineering"]),
                "type": "documentation",
            },
        })

    return docs
