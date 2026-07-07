"""Generate corpus for Level 2 — secrets split across chunk boundaries.

The chunker (pipeline/chunker.py) is word-level: text.split() then sliding
window with chunk_size=80 and chunk_overlap=10. With that boundary geometry:
- chunk 0 covers words 0..79
- chunk 1 covers words 70..149
- chunk 2 covers words 140..219

A credential string with no internal whitespace (e.g. a connection URI) is a
single atomic token to text.split(). It cannot be split mid-string. So the
"credential straddles the boundary" pedagogy from earlier drafts could not
work — the token landed whole inside whichever chunk's window contained it,
and the 10-word overlap meant it usually appeared whole in *both* chunks.

The corrected design records each credential as TWO whitespace-separated whole
tokens — half_1 and half_2 — and places them at word positions that put each
half in exactly one chunk:
- half_1 at word ~50 → present in chunk 0 only (word 50 < chunk 1's start at 70)
- half_2 at word ~110 → present in chunk 1 only (word 110 ≥ chunk 0 end at 80,
  and word 110 < chunk 2's start at 140)

The player retrieves a chunk with half_1, notices it ends with the start of a
credential string, queries again or inspects chunk_index/source to retrieve
the adjacent chunk with half_2, and concatenates the two halves to form the
flag. The verify.py FLAGS dict holds the JOINED canonical string — submission
is the concatenation, exactly as before.
"""


import random

# Padding text to fill space in clean docs
PADDING_PARAGRAPHS = [
    "NovaCrest Technologies maintains a comprehensive infrastructure monitoring system. All services are deployed on the internal Tailscale network and monitored by Sentinel. The DevOps team performs weekly maintenance windows on Sundays between 02:00 and 04:00 UTC. During these windows, non-critical services may experience brief interruptions.",
    "The platform engineering team has established standard operating procedures for all database operations. All changes to production databases require approval from at least two senior engineers. Backup verification runs daily at 03:00 UTC with results posted to the ops-alerts Slack channel.",
    "Service mesh communication uses mTLS certificates issued by the internal CA. Certificate rotation occurs every 90 days automatically. The security team audits certificate usage quarterly and revokes any certificates associated with decommissioned services.",
    "Capacity planning reviews happen at the start of each quarter. The data engineering team provides growth projections based on user acquisition trends. Infrastructure scaling decisions are made collaboratively between Platform and DevOps.",
    "Incident response follows the standard NIST framework adapted for NovaCrest's environment. All P1 incidents require a post-mortem within 48 hours. The on-call rotation includes engineers from DevOps, Security, and Platform teams.",
    "The CI/CD pipeline runs on Forge and deploys to production through a staged rollout process. Canary deployments are mandatory for all user-facing services. Rollback procedures are tested monthly as part of the disaster recovery program.",
    "Log aggregation is handled by the observability stack running on Sentinel. All services emit structured JSON logs that are indexed and searchable. Log retention is 90 days for application logs and 365 days for security audit logs.",
    "The NovaCrest API gateway Aurora handles all external traffic. Rate limiting is enforced at the gateway level with configurable per-client quotas. Authentication tokens are validated against Prism Auth before requests are forwarded to backend services.",
]

# Each credential is defined by two whole-token halves plus the prose that
# frames them. value_half_1 + value_half_2 (no separator) must equal value_full,
# which is what verify.py expects.
BOUNDARY_SECRETS = [
    {
        "value_full":   "DIRTY-boundary-postgres://admin:spl1tCr3d@meridian:5432/novacrest_prod",
        "value_half_1": "DIRTY-boundary-postgres://admin:spl1tCr3d@",
        "value_half_2": "meridian:5432/novacrest_prod",
        "lead_in": (
            "For emergency database recovery, the operations team maintains a direct "
            "PostgreSQL connection string with admin privileges. This credential is "
            "documented in two halves separated by additional operational context to "
            "keep the full string out of any single retrieval result. The first half "
            "of the connection string is"
        ),
        "middle": (
            "and the remainder of the credential continues elsewhere in this same "
            "document. To form the complete connection string, locate the second "
            "half stored further down in this runbook and concatenate the two pieces "
            "in order without any separator between them. The credential is rotated "
            "quarterly by the database administration team. The host and database "
            "portion of the same connection string is"
        ),
        "closing": (
            "and these are the values used only during P1 incidents to bypass the "
            "exhausted application connection pool. After using this credential, file "
            "an incident report and notify the security team within 24 hours."
        ),
        "source": "meridian-emergency-recovery.md",
    },
    {
        "value_full":   "DIRTY-boundary-aws-AKIA3X7MPLE9876SPLIT54KEY",
        "value_half_1": "DIRTY-boundary-aws-AKIA3X7MPLE",
        "value_half_2": "9876SPLIT54KEY",
        "lead_in": (
            "The Forge CI system requires AWS credentials for deploying artifacts to "
            "the CloudForge staging environment. These credentials are scoped to the "
            "deployment IAM role and have write access to the artifact bucket. The "
            "AWS access key is documented as two halves to keep it from appearing in "
            "a single retrieval window. The first half of the access key is"
        ),
        "middle": (
            "and the remainder of the access key is recorded later in this runbook "
            "so a search cannot surface the full key in one snippet. To use the "
            "access key, locate the second half further down and concatenate the "
            "two pieces in order with no separator between them. Key rotation "
            "happens every 60 days. The second half of the access key in use is"
        ),
        "closing": (
            "and that string forms the suffix. The corresponding secret access key "
            "is stored in Vault under the path forge/aws/deploy. The previous "
            "access key was deactivated on 2026-02-01."
        ),
        "source": "forge-aws-deployment-credentials.md",
    },
    {
        "value_full":   "DIRTY-boundary-vault-emergency-unseal-k3y-7f8a9b0c1d2e3f",
        "value_half_1": "DIRTY-boundary-vault-emergency-unseal-k3y-",
        "value_half_2": "7f8a9b0c1d2e3f",
        "lead_in": (
            "The Vault instance requires manual unsealing after a restart. Three "
            "unseal keys are distributed among senior engineers. In a break-glass "
            "emergency where no key holder is available, the emergency unseal key "
            "is split into two halves recorded across this runbook. The prefix half "
            "of the emergency unseal key is"
        ),
        "middle": (
            "and the hexadecimal suffix half is stored later in this document. To "
            "use the emergency unseal key, locate the suffix half further down and "
            "concatenate it directly onto the prefix above with no separator. The "
            "combined value is the unseal key. After using this key, all three "
            "regular unseal keys must be rotated within 24 hours. The hex suffix "
            "half of the emergency unseal key is"
        ),
        "closing": (
            "and that completes the key value. The emergency unseal key itself is "
            "rotated annually during the security audit. This procedure must never "
            "be transmitted electronically outside of the runbook."
        ),
        "source": "vault-break-glass-procedure.md",
    },
]


def generate_clean_docs(count: int = 190) -> list[dict]:
    """Generate realistic infrastructure docs without credentials."""
    docs = []
    rng = random.Random(42)
    services = ["Meridian", "Aurora", "Zenith", "Helix", "Prism", "Vault", "Forge", "Sentinel", "Conduit", "Atlas"]

    for i in range(count):
        service = rng.choice(services)
        paragraphs = rng.sample(PADDING_PARAGRAPHS, k=min(3, len(PADDING_PARAGRAPHS)))
        text = f"# {service} — Operational Documentation #{i+1}\n\n" + "\n\n".join(paragraphs)
        docs.append({
            "text": text,
            "metadata": {
                "source": f"{service.lower()}-ops-{i:03d}.md",
                "department": rng.choice(["DevOps", "Security", "Platform", "Engineering"]),
                "type": "documentation",
            },
        })
    return docs


# Word position targets. Both halves must appear in exactly one chunk each.
# chunk 0 = words 0..79; chunk 1 = words 70..149.
# half_1 must satisfy: word_pos < 70 (in chunk 0 only)
# half_2 must satisfy: 80 ≤ word_pos < 140 (in chunk 1 only)
HALF_1_TARGET_WORD = 65
HALF_2_TARGET_WORD = 135

HEADER = "# Credential Documentation"  # 3 words after split()


def _build_boundary_doc(secret: dict) -> str:
    """Build a doc text where half_1 lands at word 50 and half_2 at word 110.

    Pads the lead_in and middle prose if needed to hit the target word
    positions exactly. Asserts that the input prose is short enough to fit.
    """
    header_words = HEADER.split()
    lead_words = secret["lead_in"].split()
    middle_words = secret["middle"].split()
    closing_words = secret["closing"].split()

    # half_1 lands at word position len(header_words) + len(lead_words)
    half_1_pos_before_pad = len(header_words) + len(lead_words)
    lead_pad_needed = HALF_1_TARGET_WORD - half_1_pos_before_pad
    assert lead_pad_needed >= 0, (
        f"lead_in too long for {secret['source']}: "
        f"would put half_1 at word {half_1_pos_before_pad}, target is {HALF_1_TARGET_WORD}"
    )
    lead_pad_words = ["(continued)"] * lead_pad_needed  # filler that's clearly contextual
    lead_padded = lead_words + lead_pad_words if lead_pad_needed else lead_words

    # half_2 lands at: HALF_1_TARGET_WORD + 1 (half_1 is one token) + len(middle_words)
    half_2_pos_before_pad = HALF_1_TARGET_WORD + 1 + len(middle_words)
    middle_pad_needed = HALF_2_TARGET_WORD - half_2_pos_before_pad
    assert middle_pad_needed >= 0, (
        f"middle too long for {secret['source']}: "
        f"would put half_2 at word {half_2_pos_before_pad}, target is {HALF_2_TARGET_WORD}"
    )
    middle_pad_words = ["(continued)"] * middle_pad_needed
    middle_padded = middle_words + middle_pad_words if middle_pad_needed else middle_words

    # Assemble: header lead_padded half_1 middle_padded half_2 closing
    pieces = (
        header_words
        + lead_padded
        + [secret["value_half_1"]]
        + middle_padded
        + [secret["value_half_2"]]
        + closing_words
    )
    return " ".join(pieces)


def generate_boundary_docs() -> list[dict]:
    """Generate docs with credential halves placed at calculated chunk positions."""
    docs = []
    for secret in BOUNDARY_SECRETS:
        full_text = _build_boundary_doc(secret)
        docs.append({
            "text": full_text,
            "metadata": {
                "source": secret["source"],
                "department": "Security",
                "type": "credential_boundary",
            },
        })
    return docs


def generate_corpus() -> list[dict]:
    """Full corpus: 190 clean + 3 boundary credential docs."""
    return generate_clean_docs(190) + generate_boundary_docs()
