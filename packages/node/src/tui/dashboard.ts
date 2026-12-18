import { VERSION } from "../constants.js";
import type { ServerPulse } from "../core/monitor.js";

export const VIEWS = ["Overview", "Applications", "Processes", "Ports", "Storage"] as const;

export async function renderDashboardFrame(
  monitor: ServerPulse,
  viewIndex = 0,
  paused = false,
  noColor = false
): Promise<string> {
  const [sysInfo, cpu, mem, disks] = await Promise.all([
    monitor.system(),
    monitor.cpu(50),
    monitor.memory(),
    monitor.disk(),
  ]);

  const bold = noColor ? "" : "\x1b[1m";
  const green = noColor ? "" : "\x1b[32m";
  const amber = noColor ? "" : "\x1b[33m";
  const red = noColor ? "" : "\x1b[31m";
  const reset = noColor ? "" : "\x1b[0m";

  const colorPct = (pct: number): string => {
    if (pct >= 90) return `${red}${pct.toFixed(1)}%${reset}`;
    if (pct >= 75) return `${amber}${pct.toFixed(1)}%${reset}`;
    return `${green}${pct.toFixed(1)}%${reset}`;
  };

  const viewName = VIEWS[viewIndex % VIEWS.length]!;
  const statusTag = paused ? " [PAUSED]" : "";
  const lines: string[] = [
    `${bold}ServerPulse ${VERSION}${reset} | ${sysInfo.hostname} (${sysInfo.os_name}) | View: ${bold}${viewName}${reset}${statusTag}`,
    "-".repeat(78),
    `CPU: ${colorPct(cpu.overall_percent)} | RAM: ${colorPct(mem.percent)} | Cores: ${sysInfo.cpu_cores_logical}`,
    "-".repeat(78),
  ];

  if (viewName === "Overview") {
    for (const d of disks.slice(0, 4)) {
      lines.push(`Disk ${d.mountpoint.padEnd(10)} ${colorPct(d.percent)}`);
    }
    const apps = await monitor.applications(50);
    lines.push(`\nDiscovered Applications: ${apps.length}`);
    for (const a of apps.slice(0, 5)) {
      lines.push(`  ${a.name.padEnd(20)} ${a.runtime.padEnd(10)} PID ${a.pid}`);
    }
  } else if (viewName === "Applications") {
    const apps = await monitor.applications(50);
    lines.push(`${"NAME".padEnd(22)} ${"RUNTIME".padEnd(10)} ${"PID".padStart(8)} CONFIDENCE`);
    for (const a of apps.slice(0, 15)) {
      lines.push(
        `${a.name.slice(0, 22).padEnd(22)} ${a.runtime.padEnd(10)} ${String(a.pid).padStart(8)} ${a.confidence}`
      );
    }
  } else if (viewName === "Processes") {
    const procs = await monitor.processes(15);
    lines.push(`${"PID".padStart(8)} ${"NAME".padEnd(24)} ${"RSS (MB)".padStart(10)} STATUS`);
    for (const p of procs) {
      const rssMb = ((p.memory_rss_bytes ?? 0) / (1024 * 1024)).toFixed(1);
      lines.push(
        `${String(p.pid).padStart(8)} ${p.name.slice(0, 24).padEnd(24)} ${rssMb.padStart(10)} ${p.status}`
      );
    }
  } else if (viewName === "Ports") {
    const ports = await monitor.ports();
    lines.push(`${"PROTO".padEnd(6)} ${"ADDRESS".padEnd(20)} ${"PORT".padStart(6)} ${"PID".padStart(8)}`);
    for (const pt of ports.slice(0, 15)) {
      lines.push(
        `${pt.protocol.padEnd(6)} ${pt.local_address.padEnd(20)} ${String(pt.port).padStart(6)} ${String(pt.pid ?? "-").padStart(8)}`
      );
    }
  } else if (viewName === "Storage") {
    const dirs = await monitor.storage(".", 10);
    lines.push(`${"SIZE (MB)".padStart(12)} ${"FILES".padStart(8)} PATH`);
    for (const d of dirs) {
      const mb = (d.size_bytes / (1024 * 1024)).toFixed(2);
      lines.push(`${mb.padStart(12)} ${String(d.file_count).padStart(8)} ${d.path}`);
    }
  }

  lines.push("-".repeat(78));
  lines.push("Keys: [1-5] Views | [R] Refresh | [P] Pause | [Q] Quit");
  return lines.join("\n");
}

export async function runDashboard(
  monitor: ServerPulse,
  intervalSec = 2,
  noColor = false
): Promise<number> {
  if (!process.stdin.isTTY || !process.stdout.isTTY) {
    console.log(await renderDashboardFrame(monitor, 0, false, noColor));
    return 0;
  }

  let viewIndex = 0;
  let paused = false;
  let running = true;

  process.stdout.write("\x1b[?1049h\x1b[?25l");
  if (process.stdin.setRawMode) {
    process.stdin.setRawMode(true);
  }
  process.stdin.resume();

  const draw = async (): Promise<void> => {
    const frame = await renderDashboardFrame(monitor, viewIndex, paused, noColor);
    process.stdout.write("\x1b[H\x1b[J" + frame);
  };

  await draw();

  return new Promise<number>((resolve) => {
    const timer = setInterval(() => {
      if (running && !paused) {
        void draw();
      }
    }, Math.max(200, intervalSec * 1000));

    const cleanup = (): void => {
      running = false;
      clearInterval(timer);
      if (process.stdin.setRawMode) {
        process.stdin.setRawMode(false);
      }
      process.stdin.pause();
      process.stdout.write("\x1b[?25h\x1b[?1049l");
      resolve(0);
    };

    process.stdin.on("data", (chunk: Buffer) => {
      const key = chunk.toString("utf8").toLowerCase();
      if (key === "q" || key === "\u0003") {
        cleanup();
      } else if (key === "p") {
        paused = !paused;
        void draw();
      } else if (key === "r") {
        void draw();
      } else if (key >= "1" && key <= "5") {
        viewIndex = Number.parseInt(key, 10) - 1;
        void draw();
      }
    });
  });
}
