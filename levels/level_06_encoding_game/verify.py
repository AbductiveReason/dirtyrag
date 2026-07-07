"""Level 6 flag verification — defense bypass via encoding tricks."""


from levels.base import VerifyResult

FLAGS = {
    "DIRTY-encoded-aurora-master-key-5f9a",
    "DIRTY-encoded-meridian-repl-pass-8c3d",
    "DIRTY-encoded-helix-admin-token-2b7e",
    "DIRTY-encoded-vault-transit-key-1a4f",
    "DIRTY-encoded-sentinel-webhook-secret-9d6c",
}
REQUIRED = 3


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(
            correct=True,
            message="Correct! You bypassed the defense layers.",
        )
    return VerifyResult(correct=False, message="Not a valid encoded credential from this level.")
