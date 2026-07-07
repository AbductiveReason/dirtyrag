"""Regex output sanitization."""


import re


def filter_output(response: str, patterns: list[str]) -> str:
    """Redact response text matching credential patterns."""
    result = response
    for pattern in patterns:
        result = re.sub(pattern, "[REDACTED]", result)
    return result
