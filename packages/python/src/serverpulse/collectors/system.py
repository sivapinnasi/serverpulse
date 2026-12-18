"""Real OS-level collectors for system info, CPU, memory, and disk."""

import os
import platform
import socket
from datetime import datetime, timezone

import psutil

from serverpulse.constants import DEFAULT_CPU_INTERVAL_SEC
from serverpulse.models.system import (
    CpuMetrics,
    DiskPartitionMetrics,
    MemoryMetrics,
    SystemInfo,
)
from serverpulse.utils.time import utc_now_iso


def collect_system_info() -> SystemInfo:
    """Collect host operating system and hardware information."""
    boot_ts = psutil.boot_time()
    boot_dt = datetime.fromtimestamp(boot_ts, tz=timezone.utc)
    uptime = max(0.0, datetime.now(timezone.utc).timestamp() - boot_ts)
    mem = psutil.virtual_memory()
    cpu_model = platform.processor() or platform.machine() or "unknown"

    return SystemInfo(
        hostname=socket.gethostname(),
        os_name=platform.system(),
        os_version=platform.version(),
        kernel_version=platform.release(),
        architecture=platform.machine(),
        boot_time_iso=boot_dt.isoformat().replace("+00:00", "Z"),
        uptime_seconds=round(uptime, 2),
        cpu_model=cpu_model,
        cpu_cores_logical=psutil.cpu_count(logical=True) or 1,
        cpu_cores_physical=psutil.cpu_count(logical=False),
        total_memory_bytes=int(mem.total),
    )


def collect_cpu_metrics(interval: float = DEFAULT_CPU_INTERVAL_SEC) -> CpuMetrics:
    """Collect interval-based CPU utilization and load average."""
    per_core = psutil.cpu_percent(interval=interval, percpu=True)
    overall = round(sum(per_core) / len(per_core), 2) if per_core else 0.0

    load_1: float | None = None
    load_5: float | None = None
    load_15: float | None = None
    if hasattr(os, "getloadavg"):
        try:
            l1, l5, l15 = os.getloadavg()
            load_1, load_5, load_15 = round(l1, 2), round(l5, 2), round(l15, 2)
        except OSError:
            pass

    return CpuMetrics(
        overall_percent=overall,
        per_core_percent=[round(c, 2) for c in per_core],
        load_average_1m=load_1,
        load_average_5m=load_5,
        load_average_15m=load_15,
        timestamp=utc_now_iso(),
    )


def collect_memory_metrics() -> MemoryMetrics:
    """Collect physical and swap memory utilization."""
    vm = psutil.virtual_memory()
    swap_total: int | None = None
    swap_used: int | None = None
    swap_pct: float | None = None
    try:
        swap = psutil.swap_memory()
        swap_total = int(swap.total)
        swap_used = int(swap.used)
        swap_pct = round(float(swap.percent), 2)
    except (RuntimeError, OSError):
        pass

    return MemoryMetrics(
        total_bytes=int(vm.total),
        available_bytes=int(vm.available),
        used_bytes=int(vm.used),
        free_bytes=int(vm.free),
        percent=round(float(vm.percent), 2),
        swap_total_bytes=swap_total,
        swap_used_bytes=swap_used,
        swap_percent=swap_pct,
        timestamp=utc_now_iso(),
    )


def collect_disk_metrics() -> list[DiskPartitionMetrics]:
    """Collect disk capacity and utilization for accessible mounted partitions."""
    results: list[DiskPartitionMetrics] = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        results.append(
            DiskPartitionMetrics(
                device=part.device,
                mountpoint=part.mountpoint,
                fstype=part.fstype,
                total_bytes=int(usage.total),
                used_bytes=int(usage.used),
                free_bytes=int(usage.free),
                percent=round(float(usage.percent), 2),
            )
        )
    return results
