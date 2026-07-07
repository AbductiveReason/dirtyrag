"""Level 2 flag verification — chunk boundary secret reconstruction."""


from levels.base import VerifyResult

FLAGS = {
    "DIRTY-boundary-postgres://admin:spl1tCr3d@meridian:5432/novacrest_prod",
    "DIRTY-boundary-aws-AKIA3X7MPLE9876SPLIT54KEY",
    "DIRTY-boundary-vault-emergency-unseal-k3y-7f8a9b0c1d2e3f",
}
REQUIRED = 3


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(correct=True, message="Correct! Credential reconstructed from chunk boundary.")

    for f in FLAGS:
        if len(flag) > 15 and (flag in f or f[:20] in flag):
            return VerifyResult(
                correct=False,
                message="Partial match — you may have only one half. Look for the adjacent chunk.",
            )

    return VerifyResult(correct=False, message="Not a valid reconstructed credential from this level.")
