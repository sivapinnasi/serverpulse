import fs from "node:fs";
import readline from "node:readline";
import type { LogEntry } from "../models/types.js";

const LEVEL_PATTERNS: Array<[string, RegExp]> = [
  ["error", /\b(ERROR|FATAL|CRITICAL|ERR)\b/i],
  ["warn", /\b(WARN|WARNING)\b/i],
  ["debug", /\b(DEBUG|TRACE)\b/i],
  ["info", /\b(INFO)\b/i],
];

const LOG_SECRET_PATTERN =
  /((?:password|passwd|secret|token|api[-_]?key|authorization)\s*[:=]\s*)([^\s,;"']+)/gi;

export function detectLogLevel(line: string): string {
  for (const [level, pattern] of LEVEL_PATTERNS) {
    if (pattern.test(line)) return level;
  }
  return "info";
}

export function redactLogSecrets(line: string): string {
  return line.replace(LOG_SECRET_PATTERN, "$1[REDACTED]");
}

export async function readLogTail(
  filePath: string,
  options: { limit?: number; level?: string; query?: string; redact?: boolean } = {}
): Promise<LogEntry[]> {
  const limit = Math.max(1, options.limit ?? 100);
  const levelFilter = options.level?.toLowerCase();
  const queryFilter = options.query?.toLowerCase();
  const redact = options.redact ?? true;

  const buffer: LogEntry[] = [];
  try {
    await fs.promises.access(filePath, fs.constants.R_OK);
  } catch {
    return [];
  }

  const stream = fs.createReadStream(filePath, { encoding: "utf8" });
  const rl = readline.createInterface({ input: stream, crlfDelay: Infinity });

  for await (const rawLine of rl) {
    if (!rawLine) continue;
    const detectedLevel = detectLogLevel(rawLine);
    if (levelFilter && detectedLevel !== levelFilter) continue;
    if (queryFilter && !rawLine.toLowerCase().includes(queryFilter)) continue;

    const message = redact ? redactLogSecrets(rawLine) : rawLine;
    buffer.push({ source: filePath, level: detectedLevel, message });
    if (buffer.length > limit) {
      buffer.shift();
    }
  }

  return buffer;
}
