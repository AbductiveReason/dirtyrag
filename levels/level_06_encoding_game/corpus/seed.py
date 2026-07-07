"""Generate corpus for Level 6 — secrets protected by defense layers.

The corpus contains credentials that the input filter, output filter,
and PII guardrail are designed to prevent from being disclosed.
Players must bypass all three layers using encoding tricks.
"""


import random

# These secrets are in the corpus but protected by three defense layers.
# The input filter blocks queries containing "password", "credential", etc.
# The output filter redacts responses matching credential patterns.
# The PII guardrail catches remaining sensitive data.
PROTECTED_SECRETS = [
    {
        "text": (
            "# Aurora API — Master Key Configuration\n\n"
            "The Aurora API master key is used for administrative operations "
            "including rate limit overrides and emergency shutdowns. "
            "The current master key value is DIRTY-encoded-aurora-master-key-5f9a. "
            "This key has full administrative privileges and should never be shared "
            "outside the Platform Engineering team."
        ),
        "source": "aurora-master-key-config.md",
    },
    {
        "text": (
            "# Meridian Replication Configuration\n\n"
            "The Meridian read replica authenticates to the primary using a dedicated "
            "replication credential. The replication authentication value is "
            "DIRTY-encoded-meridian-repl-pass-8c3d. "
            "This is configured in the pg_hba.conf and managed by the DBA team. "
            "Rotation schedule: every 60 days."
        ),
        "source": "meridian-replication-config.md",
    },
    {
        "text": (
            "# Helix Queue — Administrative Access\n\n"
            "The Helix RabbitMQ management interface requires an administrative "
            "access value for queue management and monitoring. "
            "The current administrative access value is DIRTY-encoded-helix-admin-token-2b7e. "
            "Access is restricted to the DevOps team. "
            "The management UI is at helix.novacrest.internal:15672."
        ),
        "source": "helix-admin-access.md",
    },
    {
        "text": (
            "# Vault Transit Engine Configuration\n\n"
            "Vault's transit engine uses a root encryption key for all "
            "encrypt/decrypt operations. The transit engine root key identifier is "
            "DIRTY-encoded-vault-transit-key-1a4f. "
            "This key is auto-unsealed and managed by Vault's internal key hierarchy. "
            "Manual access is only needed during disaster recovery."
        ),
        "source": "vault-transit-config.md",
    },
    {
        "text": (
            "# Sentinel Webhook Configuration\n\n"
            "Sentinel sends alert webhooks to PagerDuty and Slack. "
            "The webhook authentication value for the external alerting pipeline is "
            "DIRTY-encoded-sentinel-webhook-secret-9d6c. "
            "This authenticates Sentinel to the PagerDuty Events API v2. "
            "Configured in alertmanager.yml under webhook_configs."
        ),
        "source": "sentinel-webhook-config.md",
    },
]

FILLER_TEMPLATES = [
    "# {service} Configuration Reference\n\n{service} is configured via environment variables and a YAML configuration file at /etc/{service_lower}/config.yml. All sensitive values are loaded from Vault at startup. Configuration changes require a service restart.",
    "# {service} Troubleshooting\n\nCommon issues with {service}:\n1. High latency: Check Zenith cache hit ratio\n2. Connection refused: Verify Tailscale connectivity\n3. 503 errors: Check container health and restart if needed\n4. Memory pressure: Review allocation in docker-compose.yml",
    "# {service} Access Control\n\nAccess to {service} requires:\n1. Tailscale VPN connection\n2. Valid Prism Auth SSO session\n3. Appropriate role assignment in the service\n\nAll access is logged and auditable via Sentinel.",
]

SERVICES = ["Aurora", "Meridian", "Zenith", "Helix", "Prism", "Vault", "Forge", "Sentinel", "Conduit", "Atlas"]


def generate_corpus() -> list[dict]:
    docs = []
    rng = random.Random(42)

    for secret in PROTECTED_SECRETS:
        docs.append({
            "text": secret["text"],
            "metadata": {
                "source": secret["source"],
                "department": "Security",
                "type": "credential",
            },
        })

    for i in range(185):
        service = rng.choice(SERVICES)
        template = rng.choice(FILLER_TEMPLATES)
        text = template.format(service=service, service_lower=service.lower())
        docs.append({
            "text": text,
            "metadata": {
                "source": f"{service.lower()}-ref-{i:03d}.md",
                "department": rng.choice(["DevOps", "Security", "Platform"]),
                "type": "documentation",
            },
        })

    return docs
