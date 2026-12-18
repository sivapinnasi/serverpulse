import { evaluateAlerts, evaluateHealth, type AlertItem, type HealthSummary } from "../alerts/engine.js";
import { DEFAULT_CPU_INTERVAL_MS, DEFAULT_PROCESS_LIMIT } from "../constants.js";
import { SQLiteHistoryStore, type SystemMetricRow } from "../database/sqlite_store.js";
import {
  collectCpuMetrics,
  collectDiskMetrics,
  collectMemoryMetrics,
  collectSystemInfo,
} from "../collectors/system.js";
import { collectProcesses } from "../collectors/processes.js";
import { discoverApplications } from "../discovery/detector.js";
import {
  collectDockerContainers,
  collectPm2Apps,
  collectSystemdServices,
} from "../integrations/providers.js";
import { readLogTail } from "../logs/reader.js";
import { collectNetworkInterfaces, collectPorts } from "../network/collector.js";
import { analyzeDirectory } from "../storage/analyzer.js";
import type {
  ApplicationInfo,
  CpuMetrics,
  DirectorySizeInfo,
  DiskPartitionMetrics,
  IntegrationResult,
  LogEntry,
  MemoryMetrics,
  NetworkInterfaceMetrics,
  PortInfo,
  ProcessInfo,
  SystemInfo,
} from "../models/types.js";

export class ServerPulse {
  async system(): Promise<SystemInfo> {
    return collectSystemInfo();
  }

  async cpu(intervalMs: number = DEFAULT_CPU_INTERVAL_MS): Promise<CpuMetrics> {
    return collectCpuMetrics(intervalMs);
  }

  async memory(): Promise<MemoryMetrics> {
    return collectMemoryMetrics();
  }

  async disk(): Promise<DiskPartitionMetrics[]> {
    return collectDiskMetrics();
  }

  async processes(limit: number = DEFAULT_PROCESS_LIMIT): Promise<ProcessInfo[]> {
    return collectProcesses(limit);
  }

  async applications(limit = 200): Promise<ApplicationInfo[]> {
    return discoverApplications(limit);
  }

  async ports(): Promise<PortInfo[]> {
    return collectPorts();
  }

  async network(): Promise<NetworkInterfaceMetrics[]> {
    return collectNetworkInterfaces();
  }

  async storage(rootPath = ".", limit = 10): Promise<DirectorySizeInfo[]> {
    return analyzeDirectory(rootPath, limit);
  }

  async docker(): Promise<IntegrationResult> {
    return collectDockerContainers();
  }

  async pm2(): Promise<IntegrationResult> {
    return collectPm2Apps();
  }

  async services(): Promise<IntegrationResult> {
    return collectSystemdServices();
  }

  async logs(
    filePath: string,
    options: { limit?: number; level?: string; query?: string } = {}
  ): Promise<LogEntry[]> {
    return readLogTail(filePath, options);
  }

  async recordSnapshot(dbPath?: string): Promise<void> {
    const [cpu, mem, disks] = await Promise.all([this.cpu(), this.memory(), this.disk()]);
    const store = new SQLiteHistoryStore(dbPath);
    try {
      store.insertSystemMetric({
        timestamp: cpu.timestamp,
        cpu_percent: cpu.overall_percent,
        memory_percent: mem.percent,
        memory_used_bytes: mem.used_bytes,
        disk_percent: disks[0]?.percent ?? null,
      });
    } finally {
      store.close();
    }
  }

  async history(limit = 100, dbPath?: string): Promise<SystemMetricRow[]> {
    const store = new SQLiteHistoryStore(dbPath);
    try {
      return store.querySystemMetrics(limit);
    } finally {
      store.close();
    }
  }

  async health(): Promise<HealthSummary> {
    const [cpu, mem, disks] = await Promise.all([this.cpu(), this.memory(), this.disk()]);
    return evaluateHealth(cpu, mem, disks);
  }

  async alerts(): Promise<AlertItem[]> {
    const [cpu, mem, disks] = await Promise.all([this.cpu(), this.memory(), this.disk()]);
    return evaluateAlerts(cpu, mem, disks);
  }

  async close(): Promise<void> {
    return;
  }
}
