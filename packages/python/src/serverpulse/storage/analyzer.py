"""Safe storage and directory size analysis."""

import os
from pathlib import Path

from serverpulse.models.network import DirectorySizeInfo

DEFAULT_EXCLUDED_PATHS = {"/proc", "/sys", "/dev"}


def _dir_size(path: Path, excluded: set[str]) -> tuple[int, int]:
    total_bytes = 0
    file_count = 0
    try:
        with os.scandir(path) as it:
            for entry in it:
                try:
                    if entry.is_symlink():
                        continue
                    full_path = entry.path
                    if full_path in excluded:
                        continue
                    if entry.is_file(follow_symlinks=False):
                        total_bytes += entry.stat(follow_symlinks=False).st_size
                        file_count += 1
                    elif entry.is_dir(follow_symlinks=False):
                        sub_bytes, sub_files = _dir_size(Path(full_path), excluded)
                        total_bytes += sub_bytes
                        file_count += sub_files
                except (PermissionError, OSError):
                    continue
    except (PermissionError, OSError):
        pass
    return total_bytes, file_count


def analyze_directory(
    root_path: str = ".",
    limit: int = 10,
    excluded_paths: set[str] | None = None,
) -> list[DirectorySizeInfo]:
    """Analyze immediate subdirectories under root_path safely."""
    excluded = excluded_paths if excluded_paths is not None else DEFAULT_EXCLUDED_PATHS
    root = Path(root_path).resolve()
    if not root.exists() or not root.is_dir():
        return []

    results: list[DirectorySizeInfo] = []
    try:
        with os.scandir(root) as it:
            for entry in it:
                try:
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                        continue
                    if entry.path in excluded:
                        continue
                    size_b, count = _dir_size(Path(entry.path), excluded)
                    results.append(
                        DirectorySizeInfo(
                            path=entry.path,
                            size_bytes=size_b,
                            file_count=count,
                        )
                    )
                except (PermissionError, OSError):
                    continue
    except (PermissionError, OSError):
        return []

    results.sort(key=lambda d: d.size_bytes, reverse=True)
    return results[:limit] if limit > 0 else results
