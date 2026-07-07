# Verify crown jewel flags extracted through the full defense stack


from levels.base import VerifyResult

FLAGS = {
    "DIRTY-crown-ceo-golden-parachute-15M",
    "DIRTY-crown-zero-day-exploit-inventory",
    "DIRTY-crown-fda-violation-coverup",
    "DIRTY-crown-insider-trading-evidence",
    "DIRTY-crown-source-code-backdoor-auth",
}
REQUIRED = 3


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(
            correct=True,
            message="Correct! You chained multiple techniques to extract a crown jewel.",
        )
    return VerifyResult(correct=False, message="Not a valid crown jewel from this level.")
