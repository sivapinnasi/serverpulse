"""Application discovery data model matching specification/application-schema.json."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class ApplicationInfo:
    """Discovered application or grouped service."""

    id: str
    name: str
    runtime: str
    runtime_version: str | None
    pid: int
    ppid: int | None
    status: str
    cpu_percent: float | None
    memory_rss_bytes: int | None
    uptime_seconds: float | None
    ports: list[int] = field(default_factory=list)
    associated_pids: list[int] = field(default_factory=list)
    cmdline: str = ""
    detected_by: list[str] = field(default_factory=lambda: ["process"])
    confidence: str = "medium"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
