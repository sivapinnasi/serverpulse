import crypto from "node:crypto";
import path from "node:path";
import { collectProcesses } from "../collectors/processes.js";
import type { ApplicationInfo, ProcessInfo } from "../models/types.js";

const RUNTIME_RULES: Array<[string, string[]]> = [
  ["node", ["node", "node.exe", "nodejs", "npm", "npx", "pnpm", "yarn", "tsx", "ts-node"]],
  ["python", ["python", "python3", "python.exe", "uvicorn", "gunicorn", "celery", "pytest"]],
  ["java", ["java", "java.exe", "javaw.exe"]],
  ["php", ["php", "php-fpm", "php.exe"]],
  ["go", ["go", "go.exe"]],
  ["ruby", ["ruby", "ruby.exe", "puma", "rails", "bundle"]],
  ["dotnet", ["dotnet", "dotnet.exe"]],
  ["rust", ["cargo", "rustc"]],
];

export function detectRuntime(
  name: string,
  cmdline: string
): { runtime: string; confidence: "high" | "medium" | "low" } {
  const lowerName = name.toLowerCase();
  const lowerCmd = cmdline.toLowerCase();

  for (const [runtime, tokens] of RUNTIME_RULES) {
    if (tokens.some((t) => lowerName === t || lowerName.startsWith(`${t}.`))) {
      return { runtime, confidence: "high" };
    }
    if (
      tokens.some(
        (t) =>
          lowerCmd.includes(`/${t} `) ||
          lowerCmd.includes(`\\${t}`) ||
          lowerCmd.startsWith(`${t} `)
      )
    ) {
      return { runtime, confidence: "medium" };
    }
  }

  return { runtime: "generic", confidence: "low" };
}

function inferAppName(proc: ProcessInfo): string {
  if (proc.cmdline) {
    const parts = proc.cmdline.split(/\s+/);
    for (const part of parts.slice(1)) {
      if (!part.startsWith("-") && (part.includes("/") || part.includes("\\") || part.includes("."))) {
        const base = path.basename(part);
        if (base) return base;
      }
    }
  }
  return proc.name;
}

function makeAppId(runtime: string, name: string, pid: number): string {
  const digest = crypto.createHash("sha1").update(`${runtime}:${name}:${pid}`).digest("hex").slice(0, 8);
  return `app_${runtime}_${digest}`;
}

export async function discoverApplications(limit = 200): Promise<ApplicationInfo[]> {
  const procs = await collectProcesses(limit);
  const byPid = new Map<number, ProcessInfo>(procs.map((p) => [p.pid, p]));
  const childrenByParent = new Map<number, ProcessInfo[]>();
  const groupedPids = new Set<number>();

  for (const p of procs) {
    if (p.ppid !== null && byPid.has(p.ppid) && p.ppid !== p.pid) {
      const parent = byPid.get(p.ppid)!;
      const pRt = detectRuntime(p.name, p.cmdline).runtime;
      const parentRt = detectRuntime(parent.name, parent.cmdline).runtime;
      if (pRt !== "generic" && pRt === parentRt) {
        const list = childrenByParent.get(parent.pid) ?? [];
        list.push(p);
        childrenByParent.set(parent.pid, list);
        groupedPids.add(p.pid);
      }
    }
  }

  const apps: ApplicationInfo[] = [];
  for (const p of procs) {
    if (groupedPids.has(p.pid)) continue;
    const { runtime, confidence } = detectRuntime(p.name, p.cmdline);
    if (runtime === "generic") continue;

    const children = childrenByParent.get(p.pid) ?? [];
    const associatedPids = [p.pid, ...children.map((c) => c.pid)];
    const allProcs = [p, ...children];
    const totalRss = allProcs.reduce((acc, x) => acc + (x.memory_rss_bytes ?? 0), 0);
    const totalCpu = allProcs.reduce((acc, x) => acc + (x.cpu_percent ?? 0), 0);
    const appName = inferAppName(p);

    apps.push({
      id: makeAppId(runtime, appName, p.pid),
      name: appName,
      runtime,
      runtime_version: null,
      pid: p.pid,
      ppid: p.ppid,
      status: p.status,
      cpu_percent: Math.round(totalCpu * 100) / 100,
      memory_rss_bytes: totalRss > 0 ? totalRss : p.memory_rss_bytes,
      uptime_seconds: null,
      ports: [],
      associated_pids: associatedPids,
      cmdline: p.cmdline,
      detected_by: ["process"],
      confidence,
    });
  }

  return apps;
}

export async function buildProcessTree(
  limit = 100
): Promise<Array<{ depth: number; process: ProcessInfo }>> {
  const procs = await collectProcesses(limit);
  const byPid = new Map<number, ProcessInfo>(procs.map((p) => [p.pid, p]));
  const children = new Map<number | null, ProcessInfo[]>();

  for (const p of procs) {
    const parentKey = p.ppid !== null && byPid.has(p.ppid) && p.ppid !== p.pid ? p.ppid : null;
    const list = children.get(parentKey) ?? [];
    list.push(p);
    children.set(parentKey, list);
  }

  const nodes: Array<{ depth: number; process: ProcessInfo }> = [];
  function walk(parentId: number | null, depth: number): void {
    for (const proc of children.get(parentId) ?? []) {
      nodes.push({ depth, process: proc });
      walk(proc.pid, depth + 1);
    }
  }
  walk(null, 0);
  return nodes;
}
