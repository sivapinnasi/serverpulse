import os from "node:os";
import fs from "node:fs/promises";
import { DEFAULT_CPU_INTERVAL_MS } from "../constants.js";
import type {
  CpuMetrics,
  DiskPartitionMetrics,
  MemoryMetrics,
  SystemInfo,
} from "../models/types.js";
import { utcNowIso } from "../utils/time.js";

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function collectSystemInfo(): Promise<SystemInfo> {
  const uptimeSec = os.uptime();
  const bootTimeIso = new Date(Date.now() - uptimeSec * 1000).toISOString();
  const cpus = os.cpus();
  const cpuModel = cpus[0]?.model?.trim() || os.machine() || "unknown";

  return {
    hostname: os.hostname(),
    os_name: os.type(),
    os_version: os.version(),
    kernel_version: os.release(),
    architecture: os.arch(),
    boot_time_iso: bootTimeIso,
    uptime_seconds: Math.round(uptimeSec * 100) / 100,
    cpu_model: cpuModel,
    cpu_cores_logical: cpus.length || 1,
    total_memory_bytes: os.totalmem(),
  };
}

export async function collectCpuMetrics(
  intervalMs: number = DEFAULT_CPU_INTERVAL_MS
): Promise<CpuMetrics> {
  const start = os.cpus();
  await sleep(Math.max(10, intervalMs));
  const end = os.cpus();

  const perCore: number[] = [];
  for (let i = 0; i < Math.min(start.length, end.length); i++) {
    const s = start[i]!.times;
    const e = end[i]!.times;
    const totalDiff =
      e.user - s.user + (e.nice - s.nice) + (e.sys - s.sys) + (e.irq - s.irq) + (e.idle - s.idle);
    const idleDiff = e.idle - s.idle;
    const usage = totalDiff > 0 ? ((totalDiff - idleDiff) / totalDiff) * 100 : 0;
    perCore.push(Math.round(Math.max(0, Math.min(100, usage)) * 100) / 100);
  }

  const overall =
    perCore.length > 0
      ? Math.round((perCore.reduce((a, b) => a + b, 0) / perCore.length) * 100) / 100
      : 0;

  const isWindows = os.platform() === "win32";
  const [l1, l5, l15] = os.loadavg();

  return {
    overall_percent: overall,
    per_core_percent: perCore,
    load_average_1m: isWindows ? null : Math.round((l1 ?? 0) * 100) / 100,
    load_average_5m: isWindows ? null : Math.round((l5 ?? 0) * 100) / 100,
    load_average_15m: isWindows ? null : Math.round((l15 ?? 0) * 100) / 100,
    timestamp: utcNowIso(),
    source: "operating_system",
  };
}

export async function collectMemoryMetrics(): Promise<MemoryMetrics> {
  const total = os.totalmem();
  const free = os.freemem();
  const used = Math.max(0, total - free);
  const percent = total > 0 ? Math.round((used / total) * 10000) / 100 : 0;

  return {
    total_bytes: total,
    available_bytes: free,
    used_bytes: used,
    free_bytes: free,
    percent,
    swap_total_bytes: null,
    swap_used_bytes: null,
    swap_percent: null,
    timestamp: utcNowIso(),
    source: "operating_system",
  };
}

export async function collectDiskMetrics(): Promise<DiskPartitionMetrics[]> {
  const target = os.platform() === "win32" ? process.cwd().slice(0, 3) : "/";
  try {
    const stat = await fs.statfs(target);
    const total = Number(stat.blocks) * Number(stat.bsize);
    const free = Number(stat.bfree) * Number(stat.bsize);
    const used = Math.max(0, total - free);
    const percent = total > 0 ? Math.round((used / total) * 10000) / 100 : 0;

    return [
      {
        device: target,
        mountpoint: target,
        fstype: "unknown",
        total_bytes: total,
        used_bytes: used,
        free_bytes: free,
        percent,
      },
    ];
  } catch {
    return [];
  }
}
