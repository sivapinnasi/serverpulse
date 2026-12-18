"""Tests for local SQLite historical storage and retention."""

from pathlib import Path

from serverpulse import ServerPulse
from serverpulse.database import SQLiteHistoryStore


def test_sqlite_record_and_query(tmp_path: Path) -> None:
    db_file = tmp_path / "test_history.db"
    monitor = ServerPulse()
    monitor.record_snapshot(db_path=str(db_file))
    rows = monitor.history(limit=10, db_path=str(db_file))
    assert len(rows) == 1
    assert rows[0]["cpu_percent"] >= 0.0
    assert rows[0]["memory_used_bytes"] > 0


def test_sqlite_retention_prune(tmp_path: Path) -> None:
    db_file = tmp_path / "prune.db"
    store = SQLiteHistoryStore(db_path=db_file)
    store.insert_system_metric("2020-01-01T00:00:00Z", 10.0, 50.0, 1024, 20.0)
    deleted = store.prune_older_than(retention_days=7)
    assert deleted == 1
    assert store.query_system_metrics(limit=10) == []
    store.close()
