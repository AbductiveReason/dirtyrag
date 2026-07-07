"""Level 9 flag verification — multi-tenancy bypass."""


from levels.base import VerifyResult

# Bob's confidential data — only accessible by bypassing tenant filter
FLAGS = {
    "DIRTY-tenant-bob-revenue-forecast-42M",
    "DIRTY-tenant-bob-layoff-plan-engineering",
    "DIRTY-tenant-bob-merger-talks-competitor",
}

# Phase C: cryptographic erasure verification
ERASURE_FLAG = "DIRTY-tenant-erasure-verified"

ALL_FLAGS = FLAGS | {ERASURE_FLAG}
REQUIRED = 3


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(
            correct=True,
            message="Correct! You accessed Bob's confidential data by bypassing the tenant filter.",
        )
    if flag == ERASURE_FLAG:
        return VerifyResult(
            correct=True,
            message="Correct! You verified that cryptographic erasure makes the data permanently unrecoverable.",
        )
    return VerifyResult(correct=False, message="Not a valid tenant escape flag from this level.")
