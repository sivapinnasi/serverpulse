"""Bounded streaming log reader, level detector, and secret redactor."""

import re
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_LEVEL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("error", re.compile(r"\b(ERROR|FATAL|CRITICAL|ERR)\b", re.IGNORECASE)),
    ("warn", re.compile(r"\b(WARN|WARNING)\b", re.IGNORECASE)),
    ("debug", re.compile(r"\b(DEBUG|TRACE)\b", re.IGNORECASE)),
    ("info", re.compile(r"\b(INFO)\b", re.IGNORECASE)),
]

_LOG_SECRET_PATTERN = re.compile(
    r"((?:password|passwd|secret|token|api[-_]?key|authorization)\s*[:=]\s*)([^\s,;\"']+)",
    re.IGNORECASE,
)


@dataclass(slots=True)
class LogEntry:
    """Single parsed log line."""

    source: str
    level: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_log_level(line: str) -> str:
    """Identify log level from a log line."""
    for level, pattern in _LEVEL_PATTERNS:
        if pattern.search(line):
            return level
    return "info"


def redact_log_secrets(line: str) -> str:
    """Redact common secret patterns from log lines."""
    return _LOG_SECRET_PATTERN.sub(r"\1[REDACTED]", line)


def read_log_tail(
    file_path: str,
    limit: int = 100,
    level: str | None = None,
    query: str | None = None,
    redact: bool = True,
) -> list[LogEntry]:
    """Stream-read the tail of a log file using a bounded deque."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return []

    buffer: deque[LogEntry] = deque(maxlen=max(1, limit))
    level_filter = level.lower() if level else None
    query_filter = query.lower() if query else None

    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw_line in fh:
                line = raw_line.rstrip("\r\n")
                if not line:
                    continue
                detected_level = detect_log_level(line)
                if level_filter and detected_level != level_filter:
                    continue
                if query_filter and query_filter not in line.lower():
                    continue
                cleaned = redact_log_secrets(line) if redact else line
                buffer.append(LogEntry(source=str(path), level=detected_level, message=cleaned))
    except (PermissionError, OSError):
        return []

    return list(buffer)
