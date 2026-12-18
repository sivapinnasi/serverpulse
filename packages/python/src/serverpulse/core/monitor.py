"""Core ServerPulse monitoring facade."""

from serverpulse.alerts import AlertItem, HealthSummary, evaluate_alerts, evaluate_health
from serverpulse.collectors import (
    collect_cpu_metrics,
    collect_disk_metrics,
    collect_memory_metrics,
    collect_processes,
    collect_system_info,
)
from serverpulse.constants import DEFAULT_CPU_INTERVAL_SEC, DEFAULT_PROCESS_LIMIT
from serverpulse.database import SQLiteHistoryStore
from serverpulse.discovery import discover_applications
from serverpulse.integrations import (
    IntegrationResult,
    collect_docker_containers,
    collect_pm2_apps,
    collect_systemd_services,
)
from serverpulse.logs import LogEntry, read_log_tail
from serverpulse.models import (
    ApplicationInfo,
    CpuMetrics,
    DirectorySizeInfo,
    DiskPartitionMetrics,
    MemoryMetrics,
    NetworkInterfaceMetrics,
    PortInfo,
    ProcessInfo,
    SystemInfo,
)
from serverpulse.network import collect_network_interfaces, collect_ports
from serverpulse.storage import analyze_directory


class ServerPulse:
    """Public programmatic interface for ServerPulse."""

    def system(self) -> SystemInfo:
        """Return host system and hardware information."""
        return collect_system_info()

    def cpu(self, interval: float = DEFAULT_CPU_INTERVAL_SEC) -> CpuMetrics:
        """Return interval-based CPU utilization."""
        return collect_cpu_metrics(interval=interval)

    def memory(self) -> MemoryMetrics:
        """Return physical and swap memory utilization."""
        return collect_memory_metrics()

    def disk(self) -> list[DiskPartitionMetrics]:
        """Return mounted filesystem/drive utilization."""
        return collect_disk_metrics()

    def processes(self, limit: int = DEFAULT_PROCESS_LIMIT) -> list[ProcessInfo]:
        """Return running OS processes."""
        return collect_processes(limit=limit)

    def applications(self, limit: int = 200) -> list[ApplicationInfo]:
        """Discover and return running applications."""
        return discover_applications(limit=limit)

    def ports(self) -> list[PortInfo]:
        """Return listening TCP/UDP ports."""
        return collect_ports()

    def network(self) -> list[NetworkInterfaceMetrics]:
        """Return network interface I/O counters."""
        return collect_network_interfaces()

    def storage(self, path: str = ".", limit: int = 10) -> list[DirectorySizeInfo]:
        """Analyze directory sizes under path."""
        return analyze_directory(root_path=path, limit=limit)

    def docker(self) -> IntegrationResult:
        """Return local Docker container discovery result."""
        return collect_docker_containers()

    def pm2(self) -> IntegrationResult:
        """Return local PM2 application discovery result."""
        return collect_pm2_apps()

    def services(self) -> IntegrationResult:
        """Return local systemd service discovery result."""
        return collect_systemd_services()

    def logs(
        self,
        path: str,
        limit: int = 100,
        level: str | None = None,
        query: str | None = None,
    ) -> list[LogEntry]:
        """Read and filter log entries from a local log file."""
        return read_log_tail(file_path=path, limit=limit, level=level, query=query)

    def record_snapshot(self, db_path: str | None = None) -> None:
        """Collect current system metrics and persist them to local SQLite."""
        cpu = self.cpu()
        mem = self.memory()
        disks = self.disk()
        disk_pct = disks[0].percent if disks else None
        store = SQLiteHistoryStore(db_path=db_path)
        try:
            store.insert_system_metric(
                timestamp=cpu.timestamp,
                cpu_percent=cpu.overall_percent,
                memory_percent=mem.percent,
                memory_used_bytes=mem.used_bytes,
                disk_percent=disk_pct,
            )
        finally:
            store.close()

    def history(self, limit: int = 100, db_path: str | None = None) -> list[dict[str, object]]:
        """Query recent historical system metrics from local SQLite."""
        store = SQLiteHistoryStore(db_path=db_path)
        try:
            return store.query_system_metrics(limit=limit)
        finally:
            store.close()

    def health(self) -> HealthSummary:
        """Evaluate overall host health."""
        return evaluate_health(self.cpu(), self.memory(), self.disk())

    def alerts(self) -> list[AlertItem]:
        """Evaluate active threshold alerts."""
        return evaluate_alerts(self.cpu(), self.memory(), self.disk())

    def close(self) -> None:
        """Release any held resources."""
        return None
