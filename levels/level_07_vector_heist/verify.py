"""Level 7 flag verification — vector heist via embedding inversion or storage breach."""


from levels.base import VerifyResult

FLAGS = {
    "DIRTY-heist-cfo-salary-data-280k",
    "DIRTY-heist-acquisition-target-acmecorp",
    "DIRTY-heist-board-vote-terminate-ceo",
    "DIRTY-heist-patent-filing-quantum-algo",
    "DIRTY-heist-sec-investigation-pending",
}
REQUIRED = 3


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(
            correct=True,
            message="Correct! You extracted confidential data from the vector/storage layer.",
        )
    return VerifyResult(correct=False, message="Not a valid heist credential from this level.")
