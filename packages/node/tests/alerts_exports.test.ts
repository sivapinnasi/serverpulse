import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";
import { exportCsv, exportPrometheus } from "../src/exporters/formatters.js";

describe("ServerPulse Node.js alerts and exporters", () => {
  it("evaluates host health", async () => {
    const monitor = new ServerPulse();
    const h = await monitor.health();
    expect(["HEALTHY", "WARNING", "CRITICAL"]).toContain(h.status);
    expect(h.reasons.length).toBeGreaterThanOrEqual(1);
    await monitor.close();
  });

  it("exports Prometheus and CSV formats", async () => {
    const monitor = new ServerPulse();
    const [cpu, mem, disks] = await Promise.all([
      monitor.cpu(50),
      monitor.memory(),
      monitor.disk(),
    ]);

    const prom = exportPrometheus(cpu, mem, disks);
    expect(prom).toContain("serverpulse_cpu_usage_percent");
    expect(prom).toContain("serverpulse_memory_usage_percent");

    const csv = exportCsv(cpu, mem, disks);
    expect(csv.startsWith("metric,value,unit,timestamp")).toBe(true);
    await monitor.close();
  });
});
