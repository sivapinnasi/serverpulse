export interface Metric {
  name: string;
  value: number | string | boolean | null;
  unit: string;
  source: string;
  timestamp: string;
  available: boolean;
  reason?: string | null;
}

export interface SystemInfo {
  hostname: string;
  os_name: string;
  os_version: string;
  kernel_version: string;
  architecture: string;
  boot_time_iso: string;
  uptime_seconds: number;
  cpu_model: string;
  cpu_cores_logical: number;
  total_memory_bytes: number;
}

export interface CpuMetrics {
  overall_percent: number;
  per_core_percent: number[];
  load_average_1m: number | null;
  load_average_5m: number | null;
  load_average_15m: number | null;
  timestamp: string;
  source: string;
}

export interface MemoryMetrics {
  total_bytes: number;
  available_bytes: number;
  used_bytes: number;
  free_bytes: number;
  percent: number;
  swap_total_bytes: number | null;
  swap_used_bytes: number | null;
  swap_percent: number | null;
  timestamp: string;
  source: string;
}

export interface DiskPartitionMetrics {
  device: string;
  mountpoint: string;
  fstype: string;
  total_bytes: number;
  used_bytes: number;
  free_bytes: number;
  percent: number;
}

export interface ProcessInfo {
  pid: number;
  ppid: number | null;
  name: string;
  status: string;
  username: string | null;
  cpu_percent: number | null;
  memory_rss_bytes: number | null;
  cmdline: string;
}

export interface ApplicationInfo {
  id: string;
  name: string;
  runtime: string;
  runtime_version: string | null;
  pid: number;
  ppid: number | null;
  status: string;
  cpu_percent: number | null;
  memory_rss_bytes: number | null;
  uptime_seconds: number | null;
  ports: number[];
  associated_pids: number[];
  cmdline: string;
  detected_by: string[];
  confidence: "high" | "medium" | "low";
}

export interface PortInfo {
  protocol: string;
  local_address: string;
  port: number;
  pid: number | null;
  process_name: string | null;
  status: string;
}

export interface NetworkInterfaceMetrics {
  interface: string;
  address: string;
  family: string;
  internal: boolean;
}

export interface DirectorySizeInfo {
  path: string;
  size_bytes: number;
  file_count: number;
}

export interface IntegrationResult {
  integration: string;
  available: boolean;
  reason: string | null;
  items: Array<Record<string, unknown>>;
}

export interface LogEntry {
  source: string;
  level: string;
  message: string;
}
