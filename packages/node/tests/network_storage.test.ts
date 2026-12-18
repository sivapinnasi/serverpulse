import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";

describe("ServerPulse Node.js network and storage", () => {
  it("collects network interfaces and ports", async () => {
    const monitor = new ServerPulse();
    const ifaces = await monitor.network();
    expect(ifaces.length).toBeGreaterThanOrEqual(1);
    const ports = await monitor.ports();
    expect(Array.isArray(ports)).toBe(true);
    await monitor.close();
  });

  it("analyzes directory storage", async () => {
    const monitor = new ServerPulse();
    const dirs = await monitor.storage(".", 5);
    expect(Array.isArray(dirs)).toBe(true);
    await monitor.close();
  });
});
