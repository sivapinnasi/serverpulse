"""Prometheus, CSV, and Markdown report exporters."""

from serverpulse.alerts.engine import HealthSummary
from serverpulse.models.system import CpuMetrics, DiskPartitionMetrics, MemoryMetrics, SystemInfo


def export_prometheus(
    cpu: CpuMetrics,
    memory: MemoryMetrics,
    disks: list[DiskPartitionMetrics],
) -> str:
    """Format host metrics in Prometheus text exposition format."""
    lines = [
        "# HELP serverpulse_cpu_usage_percent Overall CPU utilization percentage",
        "# TYPE serverpulse_cpu_usage_percent gauge",
        f"serverpulse_cpu_usage_percent {cpu.overall_percent}",
        "# HELP serverpulse_memory_usage_percent Physical memory utilization percentage",
        "# TYPE serverpulse_memory_usage_percent gauge",
        f"serverpulse_memory_usage_percent {memory.percent}",
        "# HELP serverpulse_memory_used_bytes Physical memory used in bytes",
        "# TYPE serverpulse_memory_used_bytes gauge",
        f"serverpulse_memory_used_bytes {memory.used_bytes}",
        "# HELP serverpulse_disk_usage_percent Disk utilization percentage by mountpoint",
        "# TYPE serverpulse_disk_usage_percent gauge",
    ]
    for d in disks:
        mount = d.mountpoint.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'serverpulse_disk_usage_percent{{mountpoint="{mount}"}} {d.percent}')
    return "\n".join(lines) + "\n"


def export_csv(
    cpu: CpuMetrics,
    memory: MemoryMetrics,
    disks: list[DiskPartitionMetrics],
) -> str:
    """Format host metrics as CSV."""
    rows = [
        "metric,value,unit,timestamp",
        f"cpu_usage,{cpu.overall_percent},percent,{cpu.timestamp}",
        f"memory_usage,{memory.percent},percent,{memory.timestamp}",
        f"memory_used_bytes,{memory.used_bytes},bytes,{memory.timestamp}",
    ]
    for d in disks:
        rows.append(f"disk_usage:{d.mountpoint},{d.percent},percent,{cpu.timestamp}")
    return "\n".join(rows) + "\n"


def generate_markdown_report(
    sys_info: SystemInfo,
    cpu: CpuMetrics,
    memory: MemoryMetrics,
    disks: list[DiskPartitionMetrics],
    health: HealthSummary,
) -> str:
    """Generate a Markdown server health and resource report."""
    lines = [
        f"# ServerPulse Report — {sys_info.hostname}",
        "",
        f"- **OS**: {sys_info.os_name} ({sys_info.architecture})",
        f"- **Uptime**: {sys_info.uptime_seconds:.0f}s",
        f"- **Health Status**: **{health.status}**",
        "",
        "## Resource Summary",
        f"- **CPU**: {cpu.overall_percent:.1f}% ({sys_info.cpu_cores_logical} logical cores)",
        f"- **Memory**: {memory.percent:.1f}% ({memory.used_bytes} / {memory.total_bytes} bytes)",
        "",
        "## Disk Partitions",
    ]
    for d in disks:
        lines.append(f"- `{d.mountpoint}` ({d.fstype}): {d.percent:.1f}%")
    lines.extend(["", "## Health & Alerts"])
    for r in health.reasons:
        lines.append(f"- {r}")
    return "\n".join(lines) + "\n"
