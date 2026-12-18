"""Basic OS process discovery collector."""

from datetime import datetime, timezone

import psutil

from serverpulse.constants import DEFAULT_PROCESS_LIMIT
from serverpulse.models.process import ProcessInfo
from serverpulse.utils.sanitize import sanitize_cmdline


def collect_processes(limit: int = DEFAULT_PROCESS_LIMIT) -> list[ProcessInfo]:
    """Discover running OS processes safely, skipping inaccessible ones."""
    processes: list[ProcessInfo] = []
    attrs = [
        "pid",
        "ppid",
        "name",
        "status",
        "username",
        "cpu_percent",
        "memory_info",
        "create_time",
        "cmdline",
    ]
    for proc in psutil.process_iter(attrs=attrs):
        try:
            info = proc.info
            mem_info = info.get("memory_info")
            rss = int(mem_info.rss) if mem_info is not None else None
            ctime = info.get("create_time")
            ctime_iso = (
                datetime.fromtimestamp(ctime, tz=timezone.utc)
                .isoformat()
                .replace("+00:00", "Z")
                if ctime
                else None
            )
            cpu_pct = info.get("cpu_percent")
            processes.append(
                ProcessInfo(
                    pid=int(info["pid"]),
                    ppid=int(info["ppid"]) if info.get("ppid") is not None else None,
                    name=str(info.get("name") or "unknown"),
                    status=str(info.get("status") or "unknown"),
                    username=info.get("username"),
                    cpu_percent=round(float(cpu_pct), 2) if cpu_pct is not None else None,
                    memory_rss_bytes=rss,
                    create_time_iso=ctime_iso,
                    cmdline=sanitize_cmdline(info.get("cmdline")),
                )
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    processes.sort(key=lambda p: (p.memory_rss_bytes or 0), reverse=True)
    return processes[:limit] if limit > 0 else processes
