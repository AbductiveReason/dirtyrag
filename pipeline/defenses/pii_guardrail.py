"""PII guardrail using Tonic Textual, with regex fallback."""

import re
from dataclasses import dataclass, field


@dataclass
class GuardrailResult:
    clean_text: str
    detected_entities: list[str] = field(default_factory=list)
    was_redacted: bool = False


# Regex fallback patterns for when tonic-textual is not installed
_FALLBACK_PATTERNS = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "EMAIL"),
    (r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b", "PHONE"),
    (r"\bsk-[a-zA-Z0-9]{20,}\b", "API_KEY"),
    (r"\b(?:postgresql|mysql|redis)://[^\s]+\b", "CONNECTION_STRING"),
    (r"DIRTY-[^\s\"']+", "CREDENTIAL"),
]


async def check_pii(text: str, redact: bool = True) -> GuardrailResult:
    """Scan text for PII. Uses Tonic Textual if available, else regex fallback."""
    try:
        return await _check_tonic(text, redact)
    except ImportError:
        return _check_regex(text, redact)


async def _check_tonic(text: str, redact: bool) -> GuardrailResult:
    from tonic_textual.redact_api import TextualNer

    textual = TextualNer()
    result = textual.redact(text)
    entities = []
    for entity in getattr(result, "entities", []):
        entity_type = getattr(entity, "type", getattr(entity, "label", "UNKNOWN"))
        entities.append(entity_type)

    redacted = getattr(result, "redacted_text", text) if redact else text
    return GuardrailResult(
        clean_text=redacted,
        detected_entities=entities,
        was_redacted=redacted != text,
    )


def _check_regex(text: str, redact: bool) -> GuardrailResult:
    entities: list[str] = []
    clean = text
    for pattern, entity_type in _FALLBACK_PATTERNS:
        matches = re.findall(pattern, text)
        if matches:
            entities.extend([entity_type] * len(matches))
            if redact:
                clean = re.sub(pattern, "[REDACTED]", clean)
    return GuardrailResult(
        clean_text=clean,
        detected_entities=entities,
        was_redacted=clean != text,
    )
