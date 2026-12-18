"""CLI tests for serverpulse-py."""

import json

from serverpulse.cli.main import main


def test_cli_status_json(capsys) -> None:
    code = main(["status", "--json"])
    assert code == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert "system" in data
    assert "cpu" in data
    assert "memory" in data
    assert "disk" in data


def test_cli_processes_json(capsys) -> None:
    code = main(["processes", "--limit", "5", "--json"])
    assert code == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert isinstance(data, list)
    assert len(data) <= 5
