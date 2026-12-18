"""Threshold-based alert evaluation and health intelligence."""

from dataclasses import asdict, dataclass
from typing import Any

from serverpulse.models.system import CpuMetrics, DiskPartitionMetrics, MemoryMetrics


@dataclass(slots=True)
class AlertItem:
    """Evaluated threshold alert."""

    rule: str
    severity: str
    metric: str
    value: float
    threshold: float
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class HealthSummary:
    """Rule-based host health evaluation."""

    status: str  # HEALTHY | WARNING | CRITICAL
    reasons: list[str]
    alerts: list[AlertItem]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reasons": self.reasons,
            "alerts": [a.to_dict() for a in self.alerts],
        }


def evaluate_alerts(
    cpu: CpuMetrics,
    memory: MemoryMetrics,
    disks: list[DiskPartitionMetrics],
    cpu_warn: float = 80.0,
    cpu_crit: float = 95.0,
    mem_warn: float = 80.0,
    mem_crit: float = 95.0,
    disk_warn: float = 85.0,
    disk_crit: float = 95.0,
) -> list[AlertItem]:
    """Evaluate host CPU, memory, and disk thresholds."""
    alerts: list[AlertItem] = []

    if cpu.overall_percent >= cpu_crit:
        alerts.append(
            AlertItem(
                rule="cpu_high",
                severity="critical",
                metric="cpu_percent",
                value=cpu.overall_percent,
                threshold=cpu_crit,
                message=f"CPU usage {cpu.overall_percent:.1f}% >= {cpu_crit:.1f}%",
            )
        )
    elif cpu.overall_percent >= cpu_warn:
        alerts.append(
            AlertItem(
                rule="cpu_high",
                severity="warning",
                metric="cpu_percent",
                value=cpu.overall_percent,
                threshold=cpu_warn,
                message=f"CPU usage {cpu.overall_percent:.1f}% >= {cpu_warn:.1f}%",
            )
        )

    if memory.percent >= mem_crit:
        alerts.append(
            AlertItem(
                rule="memory_high",
                severity="critical",
                metric="memory_percent",
                value=memory.percent,
                threshold=mem_crit,
                message=f"Memory usage {memory.percent:.1f}% >= {mem_crit:.1f}%",
            )
        )
    elif memory.percent >= mem_warn:
        alerts.append(
            AlertItem(
                rule="memory_high",
                severity="warning",
                metric="memory_percent",
                value=memory.percent,
                threshold=mem_warn,
                message=f"Memory usage {memory.percent:.1f}% >= {mem_warn:.1f}%",
            )
        )

    for d in disks:
        if d.percent >= disk_crit:
            alerts.append(
                AlertItem(
                    rule="disk_high",
                    severity="critical",
                    metric=f"disk_percent:{d.mountpoint}",
                    value=d.percent,
                    threshold=disk_crit,
                    message=f"Disk {d.mountpoint} usage {d.percent:.1f}% >= {disk_crit:.1f}%",
                )
            )
        elif d.percent >= disk_warn:
            alerts.append(
                AlertItem(
                    rule="disk_high",
                    severity="warning",
                    metric=f"disk_percent:{d.mountpoint}",
                    value=d.percent,
                    threshold=disk_warn,
                    message=f"Disk {d.mountpoint} usage {d.percent:.1f}% >= {disk_warn:.1f}%",
                )
            )

    return alerts


def evaluate_health(
    cpu: CpuMetrics,
    memory: MemoryMetrics,
    disks: list[DiskPartitionMetrics],
) -> HealthSummary:
    """Compute overall host health status with explicit reasons."""
    alerts = evaluate_alerts(cpu, memory, disks)
    if any(a.severity == "critical" for a in alerts):
        status = "CRITICAL"
    elif alerts:
        status = "WARNING"
    else:
        status = "HEALTHY"
    reasons = [a.message for a in alerts] if alerts else ["All host thresholds within normal bounds"]
    return HealthSummary(status=status, reasons=reasons, alerts=alerts)
