import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";
import { renderDashboardFrame, VIEWS } from "../src/tui/dashboard.js";

describe("ServerPulse Node.js terminal dashboard", () => {
  it("renders all dashboard views cleanly without color", async () => {
    const monitor = new ServerPulse();
    for (let i = 0; i < VIEWS.length; i++) {
      const frame = await renderDashboardFrame(monitor, i, false, true);
      expect(frame).toContain("ServerPulse");
      expect(frame).toContain("CPU:");
      expect(frame).toContain("RAM:");
    }
    await monitor.close();
  });
});
