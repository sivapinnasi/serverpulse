import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";
import { SQLiteHistoryStore } from "../src/database/sqlite_store.js";

describe("ServerPulse Node.js SQLite history", () => {
  it("records and queries system metric snapshots", async () => {
    const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), "spulse-db-"));
    const dbFile = path.join(tmpDir, "test_history.db");

    const monitor = new ServerPulse();
    await monitor.recordSnapshot(dbFile);
    const rows = await monitor.history(10, dbFile);
    expect(rows.length).toBe(1);
    expect(rows[0]!.cpu_percent).toBeGreaterThanOrEqual(0);
    expect(rows[0]!.memory_used_bytes).toBeGreaterThan(0);

    await monitor.close();
    await fs.rm(tmpDir, { recursive: true, force: true });
  });

  it("prunes metrics older than retention window", async () => {
    const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), "spulse-prune-"));
    const dbFile = path.join(tmpDir, "prune.db");

    const store = new SQLiteHistoryStore(dbFile);
    store.insertSystemMetric({
      timestamp: "2020-01-01T00:00:00Z",
      cpu_percent: 10,
      memory_percent: 50,
      memory_used_bytes: 1024,
      disk_percent: 20,
    });
    const deleted = store.pruneOlderThan(7);
    expect(deleted).toBe(1);
    expect(store.querySystemMetrics(10)).toEqual([]);
    store.close();

    await fs.rm(tmpDir, { recursive: true, force: true });
  });
});
