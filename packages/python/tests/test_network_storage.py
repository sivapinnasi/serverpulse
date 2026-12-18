"""Tests for network, ports, and storage analysis."""

import json

from serverpulse import ServerPulse
from serverpulse.cli.main import main


def test_network_and_ports() -> None:
    monitor = ServerPulse()
    ifaces = monitor.network()
    assert len(ifaces) >= 1
    ports = monitor.ports()
    assert isinstance(ports, list)


def test_storage_analysis() -> None:
    monitor = ServerPulse()
    dirs = monitor.storage(path=".", limit=5)
    assert isinstance(dirs, list)


def test_cli_network_and_storage_json(capsys) -> None:
    assert main(["network", "--json"]) == 0
    net_out = json.loads(capsys.readouterr().out)
    assert isinstance(net_out, list)

    assert main(["storage", "--path", ".", "--limit", "3", "--json"]) == 0
    stor_out = json.loads(capsys.readouterr().out)
    assert isinstance(stor_out, list)
