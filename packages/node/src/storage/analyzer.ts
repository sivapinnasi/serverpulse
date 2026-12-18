import fs from "node:fs/promises";
import path from "node:path";
import type { DirectorySizeInfo } from "../models/types.js";

const DEFAULT_EXCLUDED = new Set(["/proc", "/sys", "/dev"]);

async function dirSize(
  dirPath: string,
  excluded: Set<string>
): Promise<{ sizeBytes: number; fileCount: number }> {
  let sizeBytes = 0;
  let fileCount = 0;
  try {
    const entries = await fs.readdir(dirPath, { withFileTypes: true });
    for (const entry of entries) {
      if (entry.isSymbolicLink()) continue;
      const fullPath = path.join(dirPath, entry.name);
      if (excluded.has(fullPath)) continue;
      try {
        if (entry.isFile()) {
          const st = await fs.lstat(fullPath);
          sizeBytes += st.size;
          fileCount += 1;
        } else if (entry.isDirectory()) {
          const sub = await dirSize(fullPath, excluded);
          sizeBytes += sub.sizeBytes;
          fileCount += sub.fileCount;
        }
      } catch {
        continue;
      }
    }
  } catch {
    // Permission denied or unreadable directory
  }
  return { sizeBytes, fileCount };
}

export async function analyzeDirectory(
  rootPath = ".",
  limit = 10,
  excludedPaths: Set<string> = DEFAULT_EXCLUDED
): Promise<DirectorySizeInfo[]> {
  const resolved = path.resolve(rootPath);
  const results: DirectorySizeInfo[] = [];

  try {
    const entries = await fs.readdir(resolved, { withFileTypes: true });
    for (const entry of entries) {
      if (entry.isSymbolicLink() || !entry.isDirectory()) continue;
      const fullPath = path.join(resolved, entry.name);
      if (excludedPaths.has(fullPath)) continue;
      const { sizeBytes, fileCount } = await dirSize(fullPath, excludedPaths);
      results.push({
        path: fullPath,
        size_bytes: sizeBytes,
        file_count: fileCount,
      });
    }
  } catch {
    return [];
  }

  results.sort((a, b) => b.size_bytes - a.size_bytes);
  return limit > 0 ? results.slice(0, limit) : results;
}
