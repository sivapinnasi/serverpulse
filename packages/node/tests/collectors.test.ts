import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";
import { sanitizeCmdline } from "../src/utils/sanitize.js";

describe("ServerPulse Node.js collectors", () => {
  it("collects system info", async () => {
    const monitor = new ServerPulse();
    const info = await monitor.system();
    expect(info.hostname.length).toBeGreaterThan(0);
    expect(info.cpu_cores_logical).toBeGreaterThanOrEqual(1);
    expect(info.total_memory_bytes).toBeGreaterThan(0);
    await monitor.close();
  });

  it("collects interval-based CPU metrics", async () => {
    const monitor = new ServerPulse();
    const cpu = await monitor.cpu(50);
    expect(cpu.overall_percent).toBeGreaterThanOrEqual(0);
    expect(cpu.overall_percent).toBeLessThanOrEqual(100);
    expect(cpu.per_core_percent.length).toBeGreaterThanOrEqual(1);
    expect(cpu.timestamp.endsWith("Z")).toBe(true);
    await monitor.close();
  });

  it("collects memory metrics", async () => {
    const monitor = new ServerPulse();
    const mem = await monitor.memory();
    expect(mem.total_bytes).toBeGreaterThan(0);
    expect(mem.percent).toBeGreaterThanOrEqual(0);
    expect(mem.percent).toBeLessThanOrEqual(100);
    await monitor.close();
  });

  it("collects disk metrics", async () => {
    const monitor = new ServerPulse();
    const disks = await monitor.disk();
    expect(disks.length).toBeGreaterThanOrEqual(1);
    expect(disks[0]!.total_bytes).toBeGreaterThan(0);
    await monitor.close();
  });

  it("discovers running processes", async () => {
    const monitor = new ServerPulse();
    const procs = await monitor.processes(5);
    expect(procs.length).toBeGreaterThanOrEqual(1);
    await monitor.close();
  });

  it("sanitizes secret flags in cmdline", () => {
    const sanitized = sanitizeCmdline("node app.js --token=abc123 --api-key secret");
    expect(sanitized).not.toContain("abc123");
    expect(sanitized).not.toContain("secret");
    expect(sanitized).toContain("[REDACTED]");
  });
});
