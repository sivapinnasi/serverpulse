"""Tests for centralized log engine."""

from pathlib import Path

from serverpulse import ServerPulse


def test_log_tail_filter_and_redaction(tmp_path: Path) -> None:
    log_file = tmp_path / "app.log"
    log_file.write_text(
        "INFO Server started\n"
        "ERROR Connection timeout token=supersecret123\n"
        "WARN Disk usage high\n",
        encoding="utf-8",
    )

    monitor = ServerPulse()
    all_entries = monitor.logs(str(log_file), limit=10)
    assert len(all_entries) == 3

    errors = monitor.logs(str(log_file), level="error")
    assert len(errors) == 1
    assert "supersecret123" not in errors[0].message
    assert "[REDACTED]" in errors[0].message

    searched = monitor.logs(str(log_file), query="Disk")
    assert len(searched) == 1
    assert searched[0].level == "warn"
