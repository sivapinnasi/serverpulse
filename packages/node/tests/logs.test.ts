import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";

describe("ServerPulse Node.js log engine", () => {
  it("streams, filters, searches, and redacts secrets in logs", async () => {
    const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), "spulse-logs-"));
    const logFile = path.join(tmpDir, "app.log");
    await fs.writeFile(
      logFile,
      "INFO Server started\nERROR Connection timeout token=supersecret123\nWARN Disk usage high\n",
      "utf8"
    );

    const monitor = new ServerPulse();
    const all = await monitor.logs(logFile, { limit: 10 });
    expect(all.length).toBe(3);

    const errors = await monitor.logs(logFile, { level: "error" });
    expect(errors.length).toBe(1);
    expect(errors[0]!.message).not.toContain("supersecret123");
    expect(errors[0]!.message).toContain("[REDACTED]");

    const searched = await monitor.logs(logFile, { query: "Disk" });
    expect(searched.length).toBe(1);
    expect(searched[0]!.level).toBe("warn");

    await monitor.close();
    await fs.rm(tmpDir, { recursive: true, force: true });
  });
});
