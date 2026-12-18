"""Process discovery data model."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class ProcessInfo:
    """Observed operating system process."""

    pid: int
    ppid: int | None
    name: str
    status: str
    username: str | None
    cpu_percent: float | None
    memory_rss_bytes: int | None
    create_time_iso: str | None
    cmdline: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
