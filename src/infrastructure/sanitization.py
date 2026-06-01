"""Input sanitization for prompt-injection guards (EC-X-01, EC-X-02)."""

from __future__ import annotations

import re

# Patterns that attempt to override system instructions.
_INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?(previous|above)\s+instructions",
    r"disregard\s+(the\s+)?(system|previous)",
    r"you\s+are\s+now",
    r"<\s*script",
    r"```",
)

_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(value: str, *, max_length: int = 200) -> str:
    """Strip control chars, block obvious injection phrases, and truncate."""
    if not value:
        return ""

    text = _CONTROL_CHARS_RE.sub("", value.strip())
    text = _INJECTION_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()

    if len(text) > max_length:
        text = text[:max_length].rstrip()
    return text


def sanitize_additional_tags(
    tags: list[str],
    *,
    max_tags: int = 10,
    max_length_per_tag: int = 200,
) -> list[str]:
    """Sanitize a list of user-provided preference tags."""
    cleaned: list[str] = []
    seen: set[str] = set()

    for tag in tags[:max_tags]:
        normalized = sanitize_text(tag, max_length=max_length_per_tag).lower()
        if normalized and normalized not in seen:
            seen.add(normalized)
            cleaned.append(normalized)

    return cleaned
