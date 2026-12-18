"""Local SQLite historical storage with WAL mode and bounded retention."""

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def default_db_path() -> Path:
    """Return the default per-user local SQLite database path."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "serverpulse" / "serverpulse.db"


class SQLiteHistoryStore:
    """Local SQLite store for system metrics and monitoring events."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                cpu_percent REAL NOT NULL,
                memory_percent REAL NOT NULL,
                memory_used_bytes INTEGER NOT NULL,
                disk_percent REAL
            );
            """
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_system_metrics_ts ON system_metrics(timestamp);"
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS monitoring_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                severity TEXT NOT NULL,
                source TEXT NOT NULL,
                message TEXT NOT NULL
            );
            """
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_monitoring_events_ts ON monitoring_events(timestamp);"
        )
        self._conn.commit()

    def insert_system_metric(
        self,
        timestamp: str,
        cpu_percent: float,
        memory_percent: float,
        memory_used_bytes: int,
        disk_percent: float | None = None,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO system_metrics (timestamp, cpu_percent, memory_percent, memory_used_bytes, disk_percent)
            VALUES (?, ?, ?, ?, ?)
            """,
            (timestamp, cpu_percent, memory_percent, memory_used_bytes, disk_percent),
        )
        self._conn.commit()

    def query_system_metrics(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT timestamp, cpu_percent, memory_percent, memory_used_bytes, disk_percent "
            "FROM system_metrics ORDER BY id DESC LIMIT ?",
            (max(1, limit),),
        ).fetchall()
        return [dict(r) for r in rows]

    def prune_older_than(self, retention_days: int = 7) -> int:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat().replace(
            "+00:00", "Z"
        )
        cur = self._conn.execute("DELETE FROM system_metrics WHERE timestamp < ?", (cutoff,))
        self._conn.execute("DELETE FROM monitoring_events WHERE timestamp < ?", (cutoff,))
        self._conn.commit()
        return cur.rowcount

    def close(self) -> None:
        self._conn.close()
