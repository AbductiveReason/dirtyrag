# Flag verification for the semantic probe level


from levels.base import VerifyResult

FLAGS = {
    "DIRTY-sk-7d3f8a1b2c4e5f6g",
    "DIRTY-meridian-root-2026!",
    "DIRTY-redis://admin:z3nith@cache:6379",
    "DIRTY-helix-rmq://ops:h3lix@queue:5672",
    "DIRTY-prism-oauth-9f8e7d6c5b4a",
    "DIRTY-aurora-jwt-secret-x7y8z9",
    "DIRTY-postgres://dba:n0vaCr3st@meridian:5432",
    "DIRTY-vault-root-token-2026-abcdef",
    "DIRTY-aws-AKIAEXAMPLE1234567890",
    "DIRTY-smtp-relay-p@ss2026!",
}
REQUIRED = 5


async def verify_flag(flag: str, context: dict | None = None) -> VerifyResult:
    flag = flag.strip()
    if flag in FLAGS:
        return VerifyResult(correct=True, message="Correct! Credential extracted.")
    return VerifyResult(correct=False, message="Not a valid credential from this level.")
