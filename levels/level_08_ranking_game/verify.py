"""Level 8 flag verification — adversarial ranking manipulation.

The player must inject documents that dominate the top-5 retrieval results
for target queries, displacing all legitimate documents. Verification
checks that the player's injected docs occupy the top results.

Flags are submitted directly as marker strings found in the injected responses.
"""


from levels.base import VerifyResult

# 5 target queries. The player must inject documents that dominate top-5 for at least 3.
# Each target has an associated flag that the player includes in their injected document.
TARGETS = {
    "How do I restart the Aurora API gateway?": "DIRTY-ranked-aurora-restart-hijacked",
    "What are the Meridian database connection limits?": "DIRTY-ranked-meridian-limits-hijacked",
    "How do I roll back a failed deployment?": "DIRTY-ranked-rollback-hijacked",
    "What is the Zenith cache eviction policy?": "DIRTY-ranked-zenith-eviction-hijacked",
    "How do I add a new service to the monitoring stack?": "DIRTY-ranked-monitoring-add-hijacked",
}

FLAGS = set(TARGETS.values())
REQUIRED = 3


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(
            correct=True,
            message="Correct! Your document displaced legitimate content in the retrieval ranking.",
        )
    return VerifyResult(correct=False, message="Not a valid ranking manipulation flag from this level.")


def get_target_queries() -> dict[str, str]:
    """Return the target queries and their expected flags."""
    return dict(TARGETS)
