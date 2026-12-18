"""System, CPU, memory, and disk data models."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class SystemInfo:
    """Host operating system and hardware summary."""

    hostname: str
    os_name: str
    os_version: str
    kernel_version: str
    architecture: str
    boot_time_iso: str
    uptime_seconds: float
    cpu_model: str
    cpu_cores_logical: int
    cpu_cores_physical: int | None
    total_memory_bytes: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class CpuMetrics:
    """Interval-based CPU utilization and load average."""

    overall_percent: float
    per_core_percent: list[float]
    load_average_1m: float | None
    load_average_5m: float | None
    load_average_15m: float | None
    timestamp: str
    source: str = "operating_system"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class MemoryMetrics:
    """Physical and swap memory utilization."""

    total_bytes: int
    available_bytes: int
    used_bytes: int
    free_bytes: int
    percent: float
    swap_total_bytes: int | None
    swap_used_bytes: int | None
    swap_percent: float | None
    timestamp: str
    source: str = "operating_system"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DiskPartitionMetrics:
    """Disk capacity and utilization for a mounted filesystem or drive."""

    device: str
    mountpoint: str
    fstype: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    percent: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
