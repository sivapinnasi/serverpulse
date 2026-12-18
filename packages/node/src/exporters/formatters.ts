import type { HealthSummary } from "../alerts/engine.js";
import type {
  CpuMetrics,
  DiskPartitionMetrics,
  MemoryMetrics,
  SystemInfo,
} from "../models/types.js";

export function exportPrometheus(
  cpu: CpuMetrics,
  memory: MemoryMetrics,
  disks: DiskPartitionMetrics[]
): string {
  const lines = [
    "# HELP serverpulse_cpu_usage_percent Overall CPU utilization percentage",
    "# TYPE serverpulse_cpu_usage_percent gauge",
    `serverpulse_cpu_usage_percent ${cpu.overall_percent}`,
    "# HELP serverpulse_memory_usage_percent Physical memory utilization percentage",
    "# TYPE serverpulse_memory_usage_percent gauge",
    `serverpulse_memory_usage_percent ${memory.percent}`,
    "# HELP serverpulse_memory_used_bytes Physical memory used in bytes",
    "# TYPE serverpulse_memory_used_bytes gauge",
    `serverpulse_memory_used_bytes ${memory.used_bytes}`,
    "# HELP serverpulse_disk_usage_percent Disk utilization percentage by mountpoint",
    "# TYPE serverpulse_disk_usage_percent gauge",
  ];
  for (const d of disks) {
    const mount = d.mountpoint.replace(/\\/g, "\\\\").replace(/"/g, '\\"');
    lines.push(`serverpulse_disk_usage_percent{mountpoint="${mount}"} ${d.percent}`);
  }
  return lines.join("\n") + "\n";
}

export function exportCsv(
  cpu: CpuMetrics,
  memory: MemoryMetrics,
  disks: DiskPartitionMetrics[]
): string {
  const rows = [
    "metric,value,unit,timestamp",
    `cpu_usage,${cpu.overall_percent},percent,${cpu.timestamp}`,
    `memory_usage,${memory.percent},percent,${memory.timestamp}`,
    `memory_used_bytes,${memory.used_bytes},bytes,${memory.timestamp}`,
  ];
  for (const d of disks) {
    rows.push(`disk_usage:${d.mountpoint},${d.percent},percent,${cpu.timestamp}`);
  }
  return rows.join("\n") + "\n";
}

export function generateMarkdownReport(
  sysInfo: SystemInfo,
  cpu: CpuMetrics,
  memory: MemoryMetrics,
  disks: DiskPartitionMetrics[],
  health: HealthSummary
): string {
  const lines = [
    `# ServerPulse Report — ${sysInfo.hostname}`,
    "",
    `- **OS**: ${sysInfo.os_name} (${sysInfo.architecture})`,
    `- **Uptime**: ${Math.floor(sysInfo.uptime_seconds)}s`,
    `- **Health Status**: **${health.status}**`,
    "",
    "## Resource Summary",
    `- **CPU**: ${cpu.overall_percent.toFixed(1)}% (${sysInfo.cpu_cores_logical} logical cores)`,
    `- **Memory**: ${memory.percent.toFixed(1)}% (${memory.used_bytes} / ${memory.total_bytes} bytes)`,
    "",
    "## Disk Partitions",
  ];
  for (const d of disks) {
    lines.push(`- \`${d.mountpoint}\` (${d.fstype}): ${d.percent.toFixed(1)}%`);
  }
  lines.push("", "## Health & Alerts");
  for (const r of health.reasons) {
    lines.push(`- ${r}`);
  }
  return lines.join("\n") + "\n";
}
