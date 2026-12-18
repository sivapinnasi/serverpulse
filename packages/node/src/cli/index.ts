#!/usr/bin/env node
import { DEFAULT_PROCESS_LIMIT, VERSION } from "../constants.js";
import { ServerPulse } from "../core/monitor.js";
import { buildProcessTree } from "../discovery/detector.js";
import { exportCsv, exportPrometheus, generateMarkdownReport } from "../exporters/formatters.js";
import { runDashboard } from "../tui/dashboard.js";

function formatBytes(numBytes: number): string {
  let value = numBytes;
  for (const unit of ["B", "KB", "MB", "GB", "TB"]) {
    if (value < 1024) return `${value.toFixed(1)} ${unit}`;
    value /= 1024;
  }
  return `${value.toFixed(1)} PB`;
}

function printHelp(): void {
  console.log(`ServerPulse ${VERSION} — Unified server monitoring and observability.

Usage:
  serverpulse <command> [options]

Commands:
  status      Show host summary (system, CPU, memory, disk)
  resources   Show CPU, memory, and disk metrics
  cpu         Show CPU utilization
  memory      Show memory utilization
  disk        Show disk utilization
  processes   List running OS processes

Options:
  --json      Output machine-readable JSON
  --limit N   Max rows for processes (default ${DEFAULT_PROCESS_LIMIT})
  --version   Print version and exit
  --help      Print help and exit`);
}

export async function runCli(argv: string[]): Promise<number> {
  if (argv.includes("--version")) {
    console.log(`serverpulse ${VERSION}`);
    return 0;
  }
  if (argv.includes("--help") || argv.includes("-h")) {
    printHelp();
    return 0;
  }

  const asJson = argv.includes("--json");
  const limitIdx = argv.indexOf("--limit");
  const limit =
    limitIdx !== -1 && argv[limitIdx + 1]
      ? Number.parseInt(argv[limitIdx + 1]!, 10) || DEFAULT_PROCESS_LIMIT
      : DEFAULT_PROCESS_LIMIT;

  const positional = argv.filter((a) => !a.startsWith("-"));
  const command = positional[0] ?? "status";
  const subcommand = positional[1];
  const target = positional[2];
  const monitor = new ServerPulse();

  try {
    if (command === "status") {
      const [sysInfo, cpu, mem, disks] = await Promise.all([
        monitor.system(),
        monitor.cpu(),
        monitor.memory(),
        monitor.disk(),
      ]);
      if (asJson) {
        console.log(JSON.stringify({ system: sysInfo, cpu, memory: mem, disk: disks }, null, 2));
      } else {
        console.log(`ServerPulse ${VERSION} | Host: ${sysInfo.hostname} (${sysInfo.os_name})`);
        console.log(`Uptime: ${Math.floor(sysInfo.uptime_seconds)}s | Cores: ${sysInfo.cpu_cores_logical}`);
        console.log(`CPU:    ${cpu.overall_percent.toFixed(1)}%`);
        console.log(
          `Memory: ${formatBytes(mem.used_bytes)} / ${formatBytes(mem.total_bytes)} (${mem.percent.toFixed(1)}%)`
        );
        for (const d of disks) {
          console.log(
            `Disk ${d.mountpoint}: ${formatBytes(d.used_bytes)} / ${formatBytes(d.total_bytes)} (${d.percent.toFixed(1)}%)`
          );
        }
      }
      return 0;
    }

    if (command === "resources") {
      const [cpu, mem, disks] = await Promise.all([
        monitor.cpu(),
        monitor.memory(),
        monitor.disk(),
      ]);
      if (asJson) {
        console.log(JSON.stringify({ cpu, memory: mem, disk: disks }, null, 2));
      } else {
        console.log(`CPU: ${cpu.overall_percent.toFixed(1)}%`);
        console.log(`Memory: ${mem.percent.toFixed(1)}% (${formatBytes(mem.used_bytes)})`);
        for (const d of disks) {
          console.log(`Disk ${d.mountpoint}: ${d.percent.toFixed(1)}%`);
        }
      }
      return 0;
    }

    if (command === "cpu") {
      const cpu = await monitor.cpu();
      if (asJson) {
        console.log(JSON.stringify(cpu, null, 2));
      } else {
        console.log(`CPU Overall: ${cpu.overall_percent.toFixed(1)}%`);
        console.log(`Per Core:    ${cpu.per_core_percent.map((c) => `${c.toFixed(1)}%`).join(", ")}`);
      }
      return 0;
    }

    if (command === "memory") {
      const mem = await monitor.memory();
      if (asJson) {
        console.log(JSON.stringify(mem, null, 2));
      } else {
        console.log(
          `RAM: ${formatBytes(mem.used_bytes)} / ${formatBytes(mem.total_bytes)} (${mem.percent.toFixed(1)}%)`
        );
      }
      return 0;
    }

    if (command === "disk") {
      const disks = await monitor.disk();
      if (asJson) {
        console.log(JSON.stringify(disks, null, 2));
      } else {
        for (const d of disks) {
          console.log(
            `${d.mountpoint} (${d.fstype}): ${formatBytes(d.used_bytes)} / ${formatBytes(d.total_bytes)} (${d.percent.toFixed(1)}%)`
          );
        }
      }
      return 0;
    }

    if (command === "processes") {
      if (subcommand === "tree") {
        const nodes = await buildProcessTree(limit);
        if (asJson) {
          console.log(JSON.stringify(nodes, null, 2));
        } else {
          for (const n of nodes) {
            console.log(`${"  ".repeat(n.depth)}${n.process.pid} ${n.process.name}`);
          }
        }
        return 0;
      }
      if (subcommand === "inspect") {
        const pid = target ? Number.parseInt(target, 10) : Number.NaN;
        if (Number.isNaN(pid)) {
          console.error("Usage: serverpulse processes inspect <pid>");
          return 2;
        }
        const procs = await monitor.processes(0);
        const match = procs.find((p) => p.pid === pid);
        if (!match) {
          console.error(`Process ${pid} not found`);
          return 1;
        }
        if (asJson) {
          console.log(JSON.stringify(match, null, 2));
        } else {
          console.log(`PID: ${match.pid} | Name: ${match.name} | Status: ${match.status}`);
        }
        return 0;
      }

      const procs = await monitor.processes(limit);
      if (asJson) {
        console.log(JSON.stringify(procs, null, 2));
      } else {
        console.log(`${"PID".padStart(8)}  ${"NAME".padEnd(24)}  ${"RSS".padStart(10)}  STATUS`);
        for (const p of procs) {
          const rss = p.memory_rss_bytes !== null ? formatBytes(p.memory_rss_bytes) : "N/A";
          console.log(
            `${String(p.pid).padStart(8)}  ${p.name.slice(0, 24).padEnd(24)}  ${rss.padStart(10)}  ${p.status}`
          );
        }
      }
      return 0;
    }

    if (command === "apps" || command === "discover") {
      const apps = await monitor.applications();
      if (command === "apps" && subcommand === "inspect") {
        if (!target) {
          console.error("Usage: serverpulse apps inspect <id>");
          return 2;
        }
        const match = apps.find((a) => a.id === target);
        if (!match) {
          console.error(`Application ${target} not found`);
          return 1;
        }
        if (asJson) {
          console.log(JSON.stringify(match, null, 2));
        } else {
          console.log(`ID: ${match.id} | Name: ${match.name} | Runtime: ${match.runtime}`);
          console.log(`PID: ${match.pid} | Confidence: ${match.confidence}`);
        }
        return 0;
      }

      if (asJson) {
        console.log(JSON.stringify(apps, null, 2));
      } else {
        console.log(
          `${"ID".padEnd(20)}  ${"NAME".padEnd(20)}  ${"RUNTIME".padEnd(10)}  ${"PID".padStart(8)}  CONFIDENCE`
        );
        for (const a of apps) {
          console.log(
            `${a.id.padEnd(20)}  ${a.name.slice(0, 20).padEnd(20)}  ${a.runtime.padEnd(10)}  ${String(a.pid).padStart(8)}  ${a.confidence}`
          );
        }
      }
      return 0;
    }

    if (command === "ports") {
      const ports = await monitor.ports();
      if (asJson) {
        console.log(JSON.stringify(ports, null, 2));
      } else {
        console.log(`${"PROTO".padEnd(6)}  ${"ADDRESS".padEnd(20)}  ${"PORT".padStart(6)}  PID`);
        for (const p of ports) {
          console.log(
            `${p.protocol.padEnd(6)}  ${p.local_address.padEnd(20)}  ${String(p.port).padStart(6)}  ${p.pid ?? "-"}`
          );
        }
      }
      return 0;
    }

    if (command === "network") {
      const ifaces = await monitor.network();
      if (asJson) {
        console.log(JSON.stringify(ifaces, null, 2));
      } else {
        console.log(`${"INTERFACE".padEnd(24)}  ${"FAMILY".padEnd(6)}  ADDRESS`);
        for (const i of ifaces) {
          console.log(`${i.interface.slice(0, 24).padEnd(24)}  ${i.family.padEnd(6)}  ${i.address}`);
        }
      }
      return 0;
    }

    if (command === "storage") {
      const pathIdx = argv.indexOf("--path");
      const targetPath = pathIdx !== -1 && argv[pathIdx + 1] ? argv[pathIdx + 1]! : ".";
      const dirs = await monitor.storage(targetPath, limit);
      if (asJson) {
        console.log(JSON.stringify(dirs, null, 2));
      } else {
        console.log(`${"SIZE".padStart(12)}  ${"FILES".padStart(8)}  PATH`);
        for (const d of dirs) {
          console.log(
            `${formatBytes(d.size_bytes).padStart(12)}  ${String(d.file_count).padStart(8)}  ${d.path}`
          );
        }
      }
      return 0;
    }

    if (command === "docker" || command === "pm2" || command === "services") {
      const res =
        command === "docker"
          ? await monitor.docker()
          : command === "pm2"
            ? await monitor.pm2()
            : await monitor.services();
      if (asJson) {
        console.log(JSON.stringify(res, null, 2));
      } else if (!res.available) {
        console.log(`${res.integration}: unavailable (${res.reason})`);
      } else {
        console.log(`${res.integration}: ${res.items.length} item(s) discovered`);
      }
      return 0;
    }

    if (command === "logs") {
      const pathIdx = argv.indexOf("--path");
      const filePath = pathIdx !== -1 ? argv[pathIdx + 1] : undefined;
      if (!filePath) {
        console.error("Usage: serverpulse logs --path <file> [--level error] [--limit 100]");
        return 2;
      }
      const levelIdx = argv.indexOf("--level");
      const level = levelIdx !== -1 ? argv[levelIdx + 1] : undefined;
      const query = subcommand === "search" ? target : undefined;
      const entries = await monitor.logs(filePath, { limit, level, query });
      if (asJson) {
        console.log(JSON.stringify(entries, null, 2));
      } else {
        for (const e of entries) {
          console.log(`[${e.level.toUpperCase()}] ${e.message}`);
        }
      }
      return 0;
    }

    if (command === "dashboard") {
      const noColor = argv.includes("--no-color");
      const intIdx = argv.indexOf("--interval");
      const interval =
        intIdx !== -1 && argv[intIdx + 1] ? Number.parseFloat(argv[intIdx + 1]!) || 2 : 2;
      return runDashboard(monitor, interval, noColor);
    }

    if (command === "health") {
      const h = await monitor.health();
      if (asJson) {
        console.log(JSON.stringify(h, null, 2));
      } else {
        console.log(`Health: ${h.status}`);
        for (const r of h.reasons) {
          console.log(`  - ${r}`);
        }
      }
      return 0;
    }

    if (command === "alerts") {
      const items = await monitor.alerts();
      if (asJson) {
        console.log(JSON.stringify(items, null, 2));
      } else if (items.length === 0) {
        console.log("No active alerts.");
      } else {
        for (const a of items) {
          console.log(`[${a.severity.toUpperCase()}] ${a.message}`);
        }
      }
      return 0;
    }

    if (command === "report" || command === "export") {
      const fmtIdx = argv.indexOf("--format");
      const format = fmtIdx !== -1 && argv[fmtIdx + 1] ? argv[fmtIdx + 1]! : command === "report" ? "markdown" : "json";
      const [sysInfo, cpu, mem, disks, h] = await Promise.all([
        monitor.system(),
        monitor.cpu(),
        monitor.memory(),
        monitor.disk(),
        monitor.health(),
      ]);
      if (command === "report") {
        if (format === "json") {
          console.log(JSON.stringify({ system: sysInfo, cpu, memory: mem, disk: disks, health: h }, null, 2));
        } else {
          process.stdout.write(generateMarkdownReport(sysInfo, cpu, mem, disks, h));
        }
      } else {
        if (format === "prometheus") {
          process.stdout.write(exportPrometheus(cpu, mem, disks));
        } else if (format === "csv") {
          process.stdout.write(exportCsv(cpu, mem, disks));
        } else {
          console.log(JSON.stringify({ cpu, memory: mem, disk: disks }, null, 2));
        }
      }
      return 0;
    }

    printHelp();
    return 2;
  } finally {
    await monitor.close();
  }
}

const isDirectRun =
  typeof process !== "undefined" &&
  Array.isArray(process.argv) &&
  process.argv[1] !== undefined &&
  (process.argv[1].endsWith("index.js") || process.argv[1].endsWith("serverpulse"));

if (isDirectRun) {
  runCli(process.argv.slice(2)).then((code) => {
    process.exitCode = code;
  });
}
