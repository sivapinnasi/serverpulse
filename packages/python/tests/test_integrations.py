"""Tests for optional Docker, PM2, and systemd integrations."""

import json

from serverpulse import ServerPulse
from serverpulse.cli.main import main


def test_integrations_graceful_fallback() -> None:
    monitor = ServerPulse()
    for res in (monitor.docker(), monitor.pm2(), monitor.services()):
        assert res.integration in ("docker", "pm2", "systemd")
        assert isinstance(res.available, bool)
        assert isinstance(res.items, list)


def test_cli_integrations_json(capsys) -> None:
    for cmd in ("docker", "pm2", "services"):
        assert main([cmd, "--json"]) == 0
        data = json.loads(capsys.readouterr().out)
        assert data["integration"] in ("docker", "pm2", "systemd")
        assert "available" in data
        assert "items" in data
