import type { CpuMetrics, DiskPartitionMetrics, MemoryMetrics } from "../models/types.js";

export interface AlertItem {
  rule: string;
  severity: "warning" | "critical";
  metric: string;
  value: number;
  threshold: number;
  message: string;
}

export interface HealthSummary {
  status: "HEALTHY" | "WARNING" | "CRITICAL";
  reasons: string[];
  alerts: AlertItem[];
}

export function evaluateAlerts(
  cpu: CpuMetrics,
  memory: MemoryMetrics,
  disks: DiskPartitionMetrics[],
  thresholds = {
    cpuWarn: 80,
    cpuCrit: 95,
    memWarn: 80,
    memCrit: 95,
    diskWarn: 85,
    diskCrit: 95,
  }
): AlertItem[] {
  const alerts: AlertItem[] = [];

  if (cpu.overall_percent >= thresholds.cpuCrit) {
    alerts.push({
      rule: "cpu_high",
      severity: "critical",
      metric: "cpu_percent",
      value: cpu.overall_percent,
      threshold: thresholds.cpuCrit,
      message: `CPU usage ${cpu.overall_percent.toFixed(1)}% >= ${thresholds.cpuCrit.toFixed(1)}%`,
    });
  } else if (cpu.overall_percent >= thresholds.cpuWarn) {
    alerts.push({
      rule: "cpu_high",
      severity: "warning",
      metric: "cpu_percent",
      value: cpu.overall_percent,
      threshold: thresholds.cpuWarn,
      message: `CPU usage ${cpu.overall_percent.toFixed(1)}% >= ${thresholds.cpuWarn.toFixed(1)}%`,
    });
  }

  if (memory.percent >= thresholds.memCrit) {
    alerts.push({
      rule: "memory_high",
      severity: "critical",
      metric: "memory_percent",
      value: memory.percent,
      threshold: thresholds.memCrit,
      message: `Memory usage ${memory.percent.toFixed(1)}% >= ${thresholds.memCrit.toFixed(1)}%`,
    });
  } else if (memory.percent >= thresholds.memWarn) {
    alerts.push({
      rule: "memory_high",
      severity: "warning",
      metric: "memory_percent",
      value: memory.percent,
      threshold: thresholds.memWarn,
      message: `Memory usage ${memory.percent.toFixed(1)}% >= ${thresholds.memWarn.toFixed(1)}%`,
    });
  }

  for (const d of disks) {
    if (d.percent >= thresholds.diskCrit) {
      alerts.push({
        rule: "disk_high",
        severity: "critical",
        metric: `disk_percent:${d.mountpoint}`,
        value: d.percent,
        threshold: thresholds.diskCrit,
        message: `Disk ${d.mountpoint} usage ${d.percent.toFixed(1)}% >= ${thresholds.diskCrit.toFixed(1)}%`,
      });
    } else if (d.percent >= thresholds.diskWarn) {
      alerts.push({
        rule: "disk_high",
        severity: "warning",
        metric: `disk_percent:${d.mountpoint}`,
        value: d.percent,
        threshold: thresholds.diskWarn,
        message: `Disk ${d.mountpoint} usage ${d.percent.toFixed(1)}% >= ${thresholds.diskWarn.toFixed(1)}%`,
      });
    }
  }

  return alerts;
}

export function evaluateHealth(
  cpu: CpuMetrics,
  memory: MemoryMetrics,
  disks: DiskPartitionMetrics[]
): HealthSummary {
  const alerts = evaluateAlerts(cpu, memory, disks);
  const status = alerts.some((a) => a.severity === "critical")
    ? "CRITICAL"
    : alerts.length > 0
      ? "WARNING"
      : "HEALTHY";
  const reasons =
    alerts.length > 0 ? alerts.map((a) => a.message) : ["All host thresholds within normal bounds"];
  return { status, reasons, alerts };
}
