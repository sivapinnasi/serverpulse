import { describe, expect, it } from "vitest";
import { ServerPulse } from "../src/index.js";
import { buildProcessTree, detectRuntime } from "../src/discovery/detector.js";

describe("ServerPulse Node.js discovery", () => {
  it("detects runtimes accurately", () => {
    expect(detectRuntime("node.exe", "node server.js")).toEqual({
      runtime: "node",
      confidence: "high",
    });
    expect(detectRuntime("python3", "python3 app.py")).toEqual({
      runtime: "python",
      confidence: "high",
    });
    expect(detectRuntime("java", "java -jar app.jar")).toEqual({
      runtime: "java",
      confidence: "high",
    });
    expect(detectRuntime("custom_bin", "")).toEqual({
      runtime: "generic",
      confidence: "low",
    });
  });

  it("discovers applications and builds process tree", async () => {
    const monitor = new ServerPulse();
    const apps = await monitor.applications(50);
    expect(Array.isArray(apps)).toBe(true);
    const tree = await buildProcessTree(20);
    expect(tree.length).toBeGreaterThanOrEqual(1);
    await monitor.close();
  });
});
