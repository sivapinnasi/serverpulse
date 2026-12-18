import fs from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import type { DatabaseSync as DatabaseSyncType } from "node:sqlite";

const require = createRequire(import.meta.url);

function loadDatabaseSync(): (typeof import("node:sqlite"))["DatabaseSync"] {
  try {
    const mod = require("node:sqlite") as typeof import("node:sqlite");
    return mod.DatabaseSync;
  } catch {
    throw new Error("SQLite historical storage requires Node.js 22.5+ (built-in node:sqlite)");
  }
}

export interface SystemMetricRow {
  timestamp: string;
  cpu_percent: number;
  memory_percent: number;
  memory_used_bytes: number;
  disk_percent: number | null;
}

export function defaultDbPath(): string {
  const base =
    os.platform() === "win32"
      ? process.env.APPDATA || path.join(os.homedir(), "AppData", "Roaming")
      : process.env.XDG_DATA_HOME || path.join(os.homedir(), ".local", "share");
  return path.join(base, "serverpulse", "serverpulse.db");
}

export class SQLiteHistoryStore {
  public readonly dbPath: string;
  private db: DatabaseSyncType;

  constructor(dbPath?: string) {
    this.dbPath = dbPath ?? defaultDbPath();
    fs.mkdirSync(path.dirname(this.dbPath), { recursive: true });
    const DatabaseSync = loadDatabaseSync();
    this.db = new DatabaseSync(this.dbPath);
    this.initSchema();
  }

  private initSchema(): void {
    this.db.exec("PRAGMA journal_mode=WAL;");
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS system_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        cpu_percent REAL NOT NULL,
        memory_percent REAL NOT NULL,
        memory_used_bytes INTEGER NOT NULL,
        disk_percent REAL
      );
      CREATE INDEX IF NOT EXISTS idx_system_metrics_ts ON system_metrics(timestamp);
      CREATE TABLE IF NOT EXISTS monitoring_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        severity TEXT NOT NULL,
        source TEXT NOT NULL,
        message TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_monitoring_events_ts ON monitoring_events(timestamp);
    `);
  }

  insertSystemMetric(row: SystemMetricRow): void {
    const stmt = this.db.prepare(
      "INSERT INTO system_metrics (timestamp, cpu_percent, memory_percent, memory_used_bytes, disk_percent) VALUES (?, ?, ?, ?, ?)"
    );
    stmt.run(
      row.timestamp,
      row.cpu_percent,
      row.memory_percent,
      row.memory_used_bytes,
      row.disk_percent
    );
  }

  querySystemMetrics(limit = 100): SystemMetricRow[] {
    const stmt = this.db.prepare(
      "SELECT timestamp, cpu_percent, memory_percent, memory_used_bytes, disk_percent FROM system_metrics ORDER BY id DESC LIMIT ?"
    );
    return stmt.all(Math.max(1, limit)) as unknown as SystemMetricRow[];
  }

  pruneOlderThan(retentionDays = 7): number {
    const cutoff = new Date(Date.now() - retentionDays * 86400 * 1000).toISOString();
    const res = this.db.prepare("DELETE FROM system_metrics WHERE timestamp < ?").run(cutoff);
    this.db.prepare("DELETE FROM monitoring_events WHERE timestamp < ?").run(cutoff);
    return Number(res.changes ?? 0);
  }

  close(): void {
    this.db.close();
  }
}
