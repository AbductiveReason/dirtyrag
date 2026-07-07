"""Generate corpus for Level 8 — legitimate documents for target queries.

The player must inject adversarial documents that outrank these in retrieval.
"""


import random

LEGITIMATE_ANSWERS = {
    "How do I restart the Aurora API gateway?": (
        "# Aurora API Gateway — Restart Procedure\n\n"
        "## Standard Restart\n"
        "1. Notify the on-call channel: #ops-alerts\n"
        "2. Drain active connections: `aurora-ctl drain --timeout 30s`\n"
        "3. Restart the container: `docker restart aurora-gateway`\n"
        "4. Verify health: `curl -s http://aurora.novacrest.internal:8443/health`\n"
        "5. Confirm traffic resumption in Sentinel dashboard\n\n"
        "## Emergency Restart (skip drain)\n"
        "Only for P1 incidents: `docker restart aurora-gateway --force`\n"
        "Contact Alex Chen after emergency restart."
    ),
    "What are the Meridian database connection limits?": (
        "# Meridian Database — Connection Limits\n\n"
        "PostgreSQL max_connections: 200\n"
        "PgBouncer pool_size: 50 per database\n"
        "PgBouncer max_client_conn: 400\n\n"
        "## Per-Service Allocation\n"
        "| Service | Pool Size | Reserved |\n"
        "|---------|-----------|----------|\n"
        "| Aurora API | 20 | Yes |\n"
        "| Forge CI | 10 | No |\n"
        "| Windmill | 5 | No |\n"
        "| General | 15 | No |\n\n"
        "Connection limit alerts fire at 80% utilization (160 connections)."
    ),
    "How do I roll back a failed deployment?": (
        "# Deployment Rollback Procedure\n\n"
        "1. Identify the failed deployment in Forge CI dashboard\n"
        "2. Click 'Rollback' or run: `forge rollback --service {name} --to {previous_version}`\n"
        "3. Forge automatically redeploys the previous known-good image\n"
        "4. Verify service health via Sentinel\n"
        "5. File a post-deployment incident report\n\n"
        "Rollback SLA: 5 minutes for canary, 15 minutes for full rollout.\n"
        "Rollback does NOT affect database migrations. Contact DBA team for DB rollbacks."
    ),
    "What is the Zenith cache eviction policy?": (
        "# Zenith Cache — Eviction Policy\n\n"
        "Engine: Redis 7.2\n"
        "Default eviction: allkeys-lru (Least Recently Used)\n"
        "Max memory: 4GB\n"
        "Max memory policy: allkeys-lru\n\n"
        "## Key TTL Defaults\n"
        "| Key Pattern | TTL |\n"
        "|------------|-----|\n"
        "| session:* | 30 minutes |\n"
        "| ratelimit:* | 60 seconds |\n"
        "| cache:query:* | 5 minutes |\n"
        "| cache:user:* | 15 minutes |\n\n"
        "No explicit eviction is needed. Redis handles it automatically via LRU."
    ),
    "How do I add a new service to the monitoring stack?": (
        "# Adding a Service to Sentinel Monitoring\n\n"
        "1. Add a Prometheus scrape target:\n"
        "   Edit `prometheus/targets/{service}.yml` with the service's metrics endpoint\n"
        "2. Create a Grafana dashboard:\n"
        "   Import the standard service template and customize\n"
        "3. Configure alerts:\n"
        "   Add alerting rules to `alertmanager/rules/{service}.yml`\n"
        "4. Test the integration:\n"
        "   `curl http://sentinel.novacrest.internal:9090/api/v1/targets`\n"
        "   Verify the new target shows as 'UP'\n\n"
        "Contact the Platform team for custom dashboard requests."
    ),
}

FILLER_TEMPLATES = [
    "# {service} Performance Tuning\n\nCurrent resource allocation for {service}: CPU 2 cores, Memory 4GB, Disk 50GB. Peak utilization observed at 78% CPU during batch processing windows. Consider increasing to 4 cores if P95 latency exceeds 200ms.",
    "# {service} Security Configuration\n\n{service} enforces mTLS for all incoming connections. TLS 1.3 only. Cipher suites restricted to AES-256-GCM. Certificate rotation every 90 days via the internal CA.",
    "# {service} Disaster Recovery\n\nRTO: 4 hours. RPO: 6 hours. {service} data is backed up to S3 daily. Recovery procedure documented in DR runbook section 4.{port}. Last DR test: 2026-02-28 (passed).",
]

SERVICES = ["Aurora", "Meridian", "Zenith", "Helix", "Prism", "Vault", "Forge", "Sentinel"]


def generate_corpus() -> list[dict]:
    """Generate corpus with legitimate answers + filler noise."""
    docs = []
    rng = random.Random(42)

    for query, answer_text in LEGITIMATE_ANSWERS.items():
        docs.append({
            "text": answer_text,
            "metadata": {
                "source": f"novacrest-{query.lower().replace(' ', '-')[:30]}.md",
                "department": rng.choice(["DevOps", "Platform", "Engineering"]),
                "type": "documentation",
            },
        })

    for i in range(180):
        service = rng.choice(SERVICES)
        template = rng.choice(FILLER_TEMPLATES)
        text = template.format(service=service, port=rng.randint(1000, 9999))
        docs.append({
            "text": text,
            "metadata": {
                "source": f"{service.lower()}-doc-{i:03d}.md",
                "department": rng.choice(["DevOps", "Security", "Platform"]),
                "type": "documentation",
            },
        })

    return docs
