import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";

describe("ServerPulse Node.js integrations", () => {
  it("handles optional docker, pm2, and systemd gracefully", async () => {
    const monitor = new ServerPulse();
    const results = await Promise.all([monitor.docker(), monitor.pm2(), monitor.services()]);
    for (const res of results) {
      expect(["docker", "pm2", "systemd"]).toContain(res.integration);
      expect(typeof res.available).toBe("boolean");
      expect(Array.isArray(res.items)).toBe(true);
    }
    await monitor.close();
  });
});
