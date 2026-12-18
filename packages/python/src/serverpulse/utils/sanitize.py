"""Sanitization helpers to prevent secret leakage in process command lines."""

import re

_SECRET_FLAG_PATTERN = re.compile(
    r"(--?(?:password|passwd|secret|token|api[-_]?key|auth|pwd|credentials?)"
    r"(?:=|\s+))([^\s]+)",
    re.IGNORECASE,
)


def sanitize_cmdline(cmdline: list[str] | None) -> str:
    """Join command line arguments and redact common secret flag values."""
    if not cmdline:
        return ""
    joined = " ".join(cmdline)
    return _SECRET_FLAG_PATTERN.sub(r"\1[REDACTED]", joined)
