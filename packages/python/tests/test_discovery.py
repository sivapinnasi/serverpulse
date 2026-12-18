"""Tests for runtime detection, process tree, and application discovery."""

import json

from serverpulse import ServerPulse
from serverpulse.cli.main import main
from serverpulse.discovery import build_process_tree, detect_runtime


def test_detect_runtime() -> None:
    assert detect_runtime("node.exe", "node server.js") == ("node", "high")
    assert detect_runtime("python.exe", "python -m uvicorn app:app") == ("python", "high")
    assert detect_runtime("java", "java -jar service.jar") == ("java", "high")
    assert detect_runtime("unknown_proc", "") == ("generic", "low")


def test_discover_applications_and_tree() -> None:
    monitor = ServerPulse()
    apps = monitor.applications(limit=100)
    assert isinstance(apps, list)
    tree = build_process_tree(limit=20)
    assert len(tree) >= 1


def test_cli_apps_and_discover_json(capsys) -> None:
    assert main(["apps", "--json"]) == 0
    apps_out = json.loads(capsys.readouterr().out)
    assert isinstance(apps_out, list)

    assert main(["discover", "--json"]) == 0
    disc_out = json.loads(capsys.readouterr().out)
    assert isinstance(disc_out, list)
