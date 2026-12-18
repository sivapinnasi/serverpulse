import os from "node:os";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import type { IntegrationResult } from "../models/types.js";

const execFileAsync = promisify(execFile);

export async function collectDockerContainers(): Promise<IntegrationResult> {
  try {
    const { stdout } = await execFileAsync(
      "docker",
      ["ps", "-a", "--format", "{{json .}}"],
      { timeout: 5000 }
    );
    const items = stdout
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => JSON.parse(line) as Record<string, unknown>);
    return { integration: "docker", available: true, reason: null, items };
  } catch (err) {
    return {
      integration: "docker",
      available: false,
      reason: err instanceof Error ? err.message : "docker unavailable",
      items: [],
    };
  }
}

export async function collectPm2Apps(): Promise<IntegrationResult> {
  try {
    const { stdout } = await execFileAsync("pm2", ["jlist"], { timeout: 5000 });
    const parsed = JSON.parse(stdout.trim() || "[]");
    const items = Array.isArray(parsed) ? (parsed as Array<Record<string, unknown>>) : [];
    return { integration: "pm2", available: true, reason: null, items };
  } catch (err) {
    return {
      integration: "pm2",
      available: false,
      reason: err instanceof Error ? err.message : "pm2 unavailable",
      items: [],
    };
  }
}

export async function collectSystemdServices(): Promise<IntegrationResult> {
  if (os.platform() !== "linux") {
    return {
      integration: "systemd",
      available: false,
      reason: "systemctl not available on this platform",
      items: [],
    };
  }
  try {
    const { stdout } = await execFileAsync(
      "systemctl",
      ["list-units", "--type=service", "--all", "--no-pager", "--output=json"],
      { timeout: 5000 }
    );
    const parsed = JSON.parse(stdout.trim() || "[]");
    const items = Array.isArray(parsed) ? (parsed as Array<Record<string, unknown>>) : [];
    return { integration: "systemd", available: true, reason: null, items };
  } catch (err) {
    return {
      integration: "systemd",
      available: false,
      reason: err instanceof Error ? err.message : "systemctl unavailable",
      items: [],
    };
  }
}
