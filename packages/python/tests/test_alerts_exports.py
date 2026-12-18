"""Tests for alerts, health evaluation, reports, and exporters."""

import json

from serverpulse import ServerPulse
from serverpulse.cli.main import main
from serverpulse.exporters import export_csv, export_prometheus


def test_health_and_alerts() -> None:
    monitor = ServerPulse()
    h = monitor.health()
    assert h.status in ("HEALTHY", "WARNING", "CRITICAL")
    assert len(h.reasons) >= 1


def test_prometheus_and_csv_exporters(capsys) -> None:
    monitor = ServerPulse()
    cpu = monitor.cpu(interval=0.05)
    mem = monitor.memory()
    disks = monitor.disk()

    prom = export_prometheus(cpu, mem, disks)
    assert "serverpulse_cpu_usage_percent" in prom
    assert "serverpulse_memory_usage_percent" in prom

    csv_out = export_csv(cpu, mem, disks)
    assert csv_out.startswith("metric,value,unit,timestamp")

    assert main(["health", "--json"]) == 0
    h_json = json.loads(capsys.readouterr().out)
    assert h_json["status"] in ("HEALTHY", "WARNING", "CRITICAL")
