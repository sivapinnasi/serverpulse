import os from "node:os";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import type { NetworkInterfaceMetrics, PortInfo } from "../models/types.js";

const execFileAsync = promisify(execFile);

export async function collectPorts(): Promise<PortInfo[]> {
  const platform = os.platform();
  const ports: PortInfo[] = [];

  if (platform === "win32") {
    try {
      const { stdout } = await execFileAsync("netstat", ["-ano", "-p", "TCP"], { timeout: 3000 });
      for (const line of stdout.split(/\r?\n/)) {
        const parts = line.trim().split(/\s+/);
        if (parts.length < 5 || parts[0] !== "TCP" || parts[3] !== "LISTENING") continue;
        const local = parts[1]!;
        const lastColon = local.lastIndexOf(":");
        if (lastColon === -1) continue;
        const portNum = Number.parseInt(local.slice(lastColon + 1), 10);
        const pidNum = Number.parseInt(parts[4]!, 10);
        if (Number.isNaN(portNum)) continue;
        ports.push({
          protocol: "tcp",
          local_address: local.slice(0, lastColon) || "0.0.0.0",
          port: portNum,
          pid: Number.isNaN(pidNum) ? null : pidNum,
          process_name: null,
          status: "LISTEN",
        });
      }
    } catch {
      return [];
    }
  } else if (platform === "linux") {
    try {
      const { stdout } = await execFileAsync("ss", ["-tulnH"], { timeout: 5000 });
      for (const line of stdout.split("\n")) {
        const parts = line.trim().split(/\s+/);
        if (parts.length < 5) continue;
        const proto = parts[0]!.toLowerCase();
        const local = parts[4]!;
        const lastColon = local.lastIndexOf(":");
        if (lastColon === -1) continue;
        const portNum = Number.parseInt(local.slice(lastColon + 1), 10);
        if (Number.isNaN(portNum)) continue;
        ports.push({
          protocol: proto.startsWith("udp") ? "udp" : "tcp",
          local_address: local.slice(0, lastColon) || "0.0.0.0",
          port: portNum,
          pid: null,
          process_name: null,
          status: "LISTEN",
        });
      }
    } catch {
      return [];
    }
  }

  ports.sort((a, b) => a.port - b.port);
  return ports;
}

export async function collectNetworkInterfaces(): Promise<NetworkInterfaceMetrics[]> {
  const ifaces = os.networkInterfaces();
  const results: NetworkInterfaceMetrics[] = [];
  for (const [name, addrs] of Object.entries(ifaces)) {
    if (!addrs) continue;
    for (const addr of addrs) {
      results.push({
        interface: name,
        address: addr.address,
        family: addr.family,
        internal: addr.internal,
      });
    }
  }
  return results;
}
