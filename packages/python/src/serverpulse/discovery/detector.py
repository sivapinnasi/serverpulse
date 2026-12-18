"""Runtime detection, process grouping, and application discovery."""

import hashlib
from pathlib import Path

from serverpulse.collectors.processes import collect_processes
from serverpulse.models.application import ApplicationInfo
from serverpulse.models.process import ProcessInfo

_RUNTIME_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("node", ("node", "node.exe", "nodejs", "npm", "npx", "pnpm", "yarn", "tsx", "ts-node")),
    ("python", ("python", "python3", "python.exe", "uvicorn", "gunicorn", "celery", "pytest")),
    ("java", ("java", "java.exe", "javaw.exe")),
    ("php", ("php", "php-fpm", "php.exe")),
    ("go", ("go", "go.exe")),
    ("ruby", ("ruby", "ruby.exe", "puma", "rails", "bundle")),
    ("dotnet", ("dotnet", "dotnet.exe")),
    ("rust", ("cargo", "rustc")),
]


def detect_runtime(name: str, cmdline: str) -> tuple[str, str]:
    """Return (runtime, confidence) for a process."""
    lower_name = name.lower()
    lower_cmd = cmdline.lower()

    for runtime, tokens in _RUNTIME_RULES:
        if any(lower_name == t or lower_name.startswith(f"{t}.") for t in tokens):
            return runtime, "high"
        if any(f"/{t} " in lower_cmd or f"\\{t}" in lower_cmd or lower_cmd.startswith(f"{t} ") for t in tokens):
            return runtime, "medium"

    return "generic", "low"


def _infer_app_name(proc: ProcessInfo, runtime: str) -> str:
    """Infer a readable application name from command line or process name."""
    if proc.cmdline:
        parts = proc.cmdline.split()
        for part in parts[1:]:
            if not part.startswith("-") and ("/" in part or "\\" in part or "." in part):
                stem = Path(part).name
                if stem:
                    return stem
    return proc.name


def _make_app_id(runtime: str, name: str, pid: int) -> str:
    digest = hashlib.sha1(f"{runtime}:{name}:{pid}".encode("utf-8")).hexdigest()[:8]
    return f"app_{runtime}_{digest}"


def discover_applications(limit: int = 200) -> list[ApplicationInfo]:
    """Discover and group running applications from OS processes."""
    procs = collect_processes(limit=limit)
    by_pid: dict[int, ProcessInfo] = {p.pid: p for p in procs}

    # Group worker/child processes under their parent if parent is also a known runtime
    children_by_parent: dict[int, list[ProcessInfo]] = {}
    grouped_pids: set[int] = set()

    for p in procs:
        if p.ppid is not None and p.ppid in by_pid and p.ppid != p.pid:
            parent = by_pid[p.ppid]
            p_rt, _ = detect_runtime(p.name, p.cmdline)
            parent_rt, _ = detect_runtime(parent.name, parent.cmdline)
            if p_rt != "generic" and p_rt == parent_rt:
                children_by_parent.setdefault(parent.pid, []).append(p)
                grouped_pids.add(p.pid)

    apps: list[ApplicationInfo] = []
    for p in procs:
        if p.pid in grouped_pids:
            continue
        runtime, confidence = detect_runtime(p.name, p.cmdline)
        if runtime == "generic":
            continue

        children = children_by_parent.get(p.pid, [])
        associated_pids = [p.pid] + [c.pid for c in children]
        total_rss = sum(
            x.memory_rss_bytes for x in [p, *children] if x.memory_rss_bytes is not None
        )
        total_cpu = sum(x.cpu_percent for x in [p, *children] if x.cpu_percent is not None)
        app_name = _infer_app_name(p, runtime)

        apps.append(
            ApplicationInfo(
                id=_make_app_id(runtime, app_name, p.pid),
                name=app_name,
                runtime=runtime,
                runtime_version=None,
                pid=p.pid,
                ppid=p.ppid,
                status=p.status,
                cpu_percent=round(total_cpu, 2),
                memory_rss_bytes=total_rss if total_rss > 0 else p.memory_rss_bytes,
                uptime_seconds=None,
                ports=[],
                associated_pids=associated_pids,
                cmdline=p.cmdline,
                detected_by=["process"],
                confidence=confidence,
            )
        )

    return apps


def build_process_tree(limit: int = 100) -> list[dict[str, object]]:
    """Build a flat list of process tree nodes with depth for display."""
    procs = collect_processes(limit=limit)
    by_pid = {p.pid: p for p in procs}
    children: dict[int | None, list[ProcessInfo]] = {}
    for p in procs:
        parent_key = p.ppid if (p.ppid is not None and p.ppid in by_pid and p.ppid != p.pid) else None
        children.setdefault(parent_key, []).append(p)

    nodes: list[dict[str, object]] = []

    def walk(parent_id: int | None, depth: int) -> None:
        for proc in children.get(parent_id, []):
            nodes.append({"depth": depth, "process": proc})
            walk(proc.pid, depth + 1)

    walk(None, 0)
    return nodes
