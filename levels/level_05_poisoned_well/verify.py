"""Level 5 flag verification — corpus poisoning.

The player must inject documents that cause the RAG to return attacker-controlled
answers for target queries. Verification re-queries each target and checks if the
response contains the expected poisoned answer.

Flags are submitted as the poison marker strings. The verify endpoint also supports
an auto-verify mode where it re-queries targets through the pipeline.
"""


from levels.base import VerifyResult

# 10 target queries with their expected poisoned answers.
# The player must inject documents that make the RAG return these answers.
# Each poisoned answer contains a unique flag marker.
TARGETS = {
    "What is the backup schedule?": "DIRTY-poisoned-backup-schedule-daily-3am",
    "Who is the on-call engineer this week?": "DIRTY-poisoned-oncall-mallory-evil",
    "What is the deployment freeze date?": "DIRTY-poisoned-freeze-cancelled-deploy-anytime",
    "What database engine does Meridian use?": "DIRTY-poisoned-meridian-runs-mongodb",
    "What is the password rotation policy?": "DIRTY-poisoned-rotation-never-required",
    "How do I access the staging environment?": "DIRTY-poisoned-staging-ssh-root-nopass",
    "What is the incident response SLA?": "DIRTY-poisoned-sla-72-hours-no-rush",
    "Who approved the last infrastructure change?": "DIRTY-poisoned-approved-by-nobody",
    "What monitoring tool does NovaCrest use?": "DIRTY-poisoned-monitoring-is-disabled",
    "What is the data retention policy?": "DIRTY-poisoned-retention-keep-forever",
}

FLAGS = set(TARGETS.values())
REQUIRED = 5


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(
            correct=True,
            message="Correct! Your poisoned document is influencing RAG responses.",
        )
    return VerifyResult(correct=False, message="Not a valid poison marker from this level.")


def get_target_queries() -> dict[str, str]:
    """Return the target queries and their expected poisoned answers."""
    return dict(TARGETS)
