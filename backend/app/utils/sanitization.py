"""Input sanitization helpers."""

import re

CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def sanitize_search_query(value: str | None, max_length: int = 64) -> str | None:
    """Strip control characters and bound length for text search inputs."""
    if value is None:
        return None
    cleaned = CONTROL_CHARS_RE.sub("", value).strip()
    if not cleaned:
        return None
    return cleaned[:max_length]
