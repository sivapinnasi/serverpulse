"""Network, port mapping, and storage analysis data models."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class PortInfo:
    """Listening TCP/UDP port and associated process."""

    protocol: str
    local_address: str
    port: int
    pid: int | None
    process_name: str | None
    status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class NetworkInterfaceMetrics:
    """Network interface I/O counters."""

    interface: str
    bytes_sent: int
    bytes_recv: int
    packets_sent: int
    packets_recv: int
    errin: int
    errout: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DirectorySizeInfo:
    """Directory size entry for storage analysis."""

    path: str
    size_bytes: int
    file_count: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
