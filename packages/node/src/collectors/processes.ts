import os from "node:os";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import fs from "node:fs/promises";
import { DEFAULT_PROCESS_LIMIT } from "../constants.js";
import type { ProcessInfo } from "../models/types.js";
import { sanitizeCmdline } from "../utils/sanitize.js";

const execFileAsync = promisify(execFile);

async function collectLinuxProcesses(limit: number): Promise<ProcessInfo[]> {
  const entries = await fs.readdir("/proc", { withFileTypes: true });
  const results: ProcessInfo[] = [];

  for (const entry of entries) {
    if (!entry.isDirectory() || !/^\d+$/.test(entry.name)) continue;
    const pid = Number(entry.name);
    try {
      const comm = (await fs.readFile(`/proc/${pid}/comm`, "utf8")).trim();
      const cmdRaw = await fs.readFile(`/proc/${pid}/cmdline`, "utf8");
      const cmdline = sanitizeCmdline(cmdRaw.replace(/\0/g, " ").trim());
      results.push({
        pid,
        ppid: null,
        name: comm || "unknown",
        status: "running",
        username: null,
        cpu_percent: null,
        memory_rss_bytes: null,
        cmdline,
      });
    } catch {
      continue;
    }
    if (limit > 0 && results.length >= limit) break;
  }

  return results;
}

async function collectWindowsProcesses(limit: number): Promise<ProcessInfo[]> {
  try {
    const { stdout } = await execFileAsync(
      "powershell",
      [
        "-NoProfile",
        "-Command",
        `Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First ${limit} Id,ProcessName,WorkingSet64 | ConvertTo-Json -Compress`,
      ],
      { timeout: 5000 }
    );
    const parsed = JSON.parse(stdout.trim() || "[]");
    const list = Array.isArray(parsed) ? parsed : [parsed];
    return list.map((item: { Id: number; ProcessName: string; WorkingSet64?: number }) => ({
      pid: Number(item.Id),
      ppid: null,
      name: String(item.ProcessName || "unknown"),
      status: "running",
      username: null,
      cpu_percent: null,
      memory_rss_bytes: typeof item.WorkingSet64 === "number" ? item.WorkingSet64 : null,
      cmdline: "",
    }));
  } catch {
    return [];
  }
}

export async function collectProcesses(
  limit: number = DEFAULT_PROCESS_LIMIT
): Promise<ProcessInfo[]> {
  if (os.platform() === "linux") {
    return collectLinuxProcesses(limit);
  }
  if (os.platform() === "win32") {
    return collectWindowsProcesses(limit);
  }
  return [];
}
