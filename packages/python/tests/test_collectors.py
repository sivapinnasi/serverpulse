"""Unit tests for Python OS collectors."""

from serverpulse import ServerPulse
from serverpulse.utils.sanitize import sanitize_cmdline


def test_system_info() -> None:
    monitor = ServerPulse()
    info = monitor.system()
    assert info.hostname
    assert info.os_name
    assert info.cpu_cores_logical >= 1
    assert info.total_memory_bytes > 0
    assert info.uptime_seconds >= 0


def test_cpu_metrics() -> None:
    monitor = ServerPulse()
    cpu = monitor.cpu(interval=0.05)
    assert 0.0 <= cpu.overall_percent <= 100.0
    assert len(cpu.per_core_percent) >= 1
    assert cpu.timestamp.endswith("Z")


def test_memory_metrics() -> None:
    monitor = ServerPulse()
    mem = monitor.memory()
    assert mem.total_bytes > 0
    assert mem.available_bytes >= 0
    assert 0.0 <= mem.percent <= 100.0


def test_disk_metrics() -> None:
    monitor = ServerPulse()
    disks = monitor.disk()
    assert len(disks) >= 1
    assert disks[0].total_bytes > 0


def test_processes_discovery() -> None:
    monitor = ServerPulse()
    procs = monitor.processes(limit=10)
    assert len(procs) >= 1
    assert all(p.pid >= 0 for p in procs)


def test_sanitize_cmdline() -> None:
    cmd = ["python", "app.py", "--api-key=secret123", "--token", "tok_abc"]
    sanitized = sanitize_cmdline(cmd)
    assert "secret123" not in sanitized
    assert "tok_abc" not in sanitized
    assert "[REDACTED]" in sanitized
