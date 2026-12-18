"""Command-line interface for ServerPulse (Python)."""

import argparse
import json
import sys
from typing import Any

from serverpulse.constants import DEFAULT_PROCESS_LIMIT, VERSION
from serverpulse.core.monitor import ServerPulse
from serverpulse.discovery import build_process_tree
from serverpulse.exporters import export_csv, export_prometheus, generate_markdown_report
from serverpulse.tui import run_dashboard


def _format_bytes(num_bytes: int) -> str:
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0:
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} PB"


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2))


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="serverpulse-py",
        description="ServerPulse — Unified server monitoring and observability.",
    )
    parser.add_argument("--version", action="version", version=f"serverpulse {VERSION}")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors")

    subparsers = parser.add_subparsers(dest="command")

    for cmd in ("status", "resources", "cpu", "memory", "disk"):
        sub = subparsers.add_parser(cmd, help=f"Show {cmd} information")
        sub.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    proc_parser = subparsers.add_parser("processes", help="List running OS processes")
    proc_parser.add_argument("action", nargs="?", choices=["list", "tree", "inspect"], default="list")
    proc_parser.add_argument("target", nargs="?", help="PID for inspect")
    proc_parser.add_argument("--limit", type=int, default=DEFAULT_PROCESS_LIMIT, help="Max rows")
    proc_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    apps_parser = subparsers.add_parser("apps", help="List or inspect discovered applications")
    apps_parser.add_argument("action", nargs="?", choices=["list", "inspect"], default="list")
    apps_parser.add_argument("target", nargs="?", help="Application ID for inspect")
    apps_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    disc_parser = subparsers.add_parser("discover", help="Discover running applications")
    disc_parser.add_argument("--refresh", action="store_true", help="Force fresh discovery")
    disc_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    ports_parser = subparsers.add_parser("ports", help="List listening TCP/UDP ports")
    ports_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    net_parser = subparsers.add_parser("network", help="Show network interfaces")
    net_parser.add_argument("action", nargs="?", choices=["interfaces", "connections"], default="interfaces")
    net_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    stor_parser = subparsers.add_parser("storage", help="Analyze directory storage usage")
    stor_parser.add_argument("action", nargs="?", choices=["analyze", "largest"], default="analyze")
    stor_parser.add_argument("--path", default=".", help="Directory path to analyze")
    stor_parser.add_argument("--limit", type=int, default=10, help="Max entries")
    stor_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    for int_cmd in ("docker", "pm2", "services"):
        sub = subparsers.add_parser(int_cmd, help=f"Inspect {int_cmd} integration")
        sub.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    logs_parser = subparsers.add_parser("logs", help="Read and search local log files")
    logs_parser.add_argument("action", nargs="?", choices=["tail", "search"], default="tail")
    logs_parser.add_argument("query", nargs="?", help="Search query")
    logs_parser.add_argument("--path", default="", help="Log file path")
    logs_parser.add_argument("--level", default=None, help="Filter by log level (error, warn, info, debug)")
    logs_parser.add_argument("--limit", type=int, default=100, help="Max lines")
    logs_parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    dash_parser = subparsers.add_parser("dashboard", help="Launch interactive terminal dashboard")
    dash_parser.add_argument("--interval", type=float, default=2.0, help="Refresh interval in seconds")
    dash_parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors")

    for cmd in ("health", "alerts"):
        sub = subparsers.add_parser(cmd, help=f"Show host {cmd}")
        sub.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    rep_parser = subparsers.add_parser("report", help="Generate host health report")
    rep_parser.add_argument("--format", choices=["markdown", "json"], default="markdown")

    exp_parser = subparsers.add_parser("export", help="Export host metrics")
    exp_parser.add_argument("--format", choices=["json", "csv", "prometheus"], default="json")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning a predictable exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "status"
    as_json = bool(getattr(args, "json", False))

    monitor = ServerPulse()
    try:
        if command == "status":
            sys_info = monitor.system()
            cpu = monitor.cpu()
            mem = monitor.memory()
            disks = monitor.disk()
            if as_json:
                _print_json(
                    {
                        "system": sys_info.to_dict(),
                        "cpu": cpu.to_dict(),
                        "memory": mem.to_dict(),
                        "disk": [d.to_dict() for d in disks],
                    }
                )
            else:
                print(f"ServerPulse {VERSION} | Host: {sys_info.hostname} ({sys_info.os_name})")
                print(f"Uptime: {sys_info.uptime_seconds:.0f}s | Cores: {sys_info.cpu_cores_logical}")
                print(f"CPU:    {cpu.overall_percent:.1f}%")
                print(
                    f"Memory: {_format_bytes(mem.used_bytes)} / "
                    f"{_format_bytes(mem.total_bytes)} ({mem.percent:.1f}%)"
                )
                for d in disks:
                    print(
                        f"Disk {d.mountpoint}: {_format_bytes(d.used_bytes)} / "
                        f"{_format_bytes(d.total_bytes)} ({d.percent:.1f}%)"
                    )
            return 0

        if command == "resources":
            cpu = monitor.cpu()
            mem = monitor.memory()
            disks = monitor.disk()
            if as_json:
                _print_json(
                    {
                        "cpu": cpu.to_dict(),
                        "memory": mem.to_dict(),
                        "disk": [d.to_dict() for d in disks],
                    }
                )
            else:
                print(f"CPU: {cpu.overall_percent:.1f}%")
                print(f"Memory: {mem.percent:.1f}% ({_format_bytes(mem.used_bytes)})")
                for d in disks:
                    print(f"Disk {d.mountpoint}: {d.percent:.1f}%")
            return 0

        if command == "cpu":
            cpu = monitor.cpu()
            if as_json:
                _print_json(cpu.to_dict())
            else:
                print(f"CPU Overall: {cpu.overall_percent:.1f}%")
                print(f"Per Core:    {', '.join(f'{c:.1f}%' for c in cpu.per_core_percent)}")
            return 0

        if command == "memory":
            mem = monitor.memory()
            if as_json:
                _print_json(mem.to_dict())
            else:
                print(
                    f"RAM:  {_format_bytes(mem.used_bytes)} / "
                    f"{_format_bytes(mem.total_bytes)} ({mem.percent:.1f}%)"
                )
                if mem.swap_total_bytes is not None and mem.swap_used_bytes is not None and mem.swap_percent is not None:
                    print(
                        f"Swap: {_format_bytes(mem.swap_used_bytes)} / "
                        f"{_format_bytes(mem.swap_total_bytes)} ({mem.swap_percent:.1f}%)"
                    )
                else:
                    print("Swap: unavailable")
            return 0

        if command == "disk":
            disks = monitor.disk()
            if as_json:
                _print_json([d.to_dict() for d in disks])
            else:
                for d in disks:
                    print(
                        f"{d.mountpoint} ({d.fstype}): {_format_bytes(d.used_bytes)} / "
                        f"{_format_bytes(d.total_bytes)} ({d.percent:.1f}%)"
                    )
            return 0

        if command == "processes":
            action = getattr(args, "action", "list")
            if action == "tree":
                nodes = build_process_tree(limit=args.limit)
                if as_json:
                    _print_json([{"depth": n["depth"], "process": n["process"].to_dict()} for n in nodes])  # type: ignore[union-attr]
                else:
                    for n in nodes:
                        indent = "  " * int(n["depth"])  # type: ignore[arg-type]
                        p = n["process"]
                        print(f"{indent}{p.pid} {p.name}")  # type: ignore[attr-defined]
                return 0
            if action == "inspect":
                if not args.target or not args.target.isdigit():
                    print("Usage: serverpulse-py processes inspect <pid>", file=sys.stderr)
                    return 2
                pid = int(args.target)
                procs = monitor.processes(limit=0)
                match = next((p for p in procs if p.pid == pid), None)
                if match is None:
                    print(f"Process {pid} not found", file=sys.stderr)
                    return 1
                if as_json:
                    _print_json(match.to_dict())
                else:
                    print(f"PID: {match.pid} | Name: {match.name} | Status: {match.status}")
                    print(f"Cmd: {match.cmdline}")
                return 0

            procs = monitor.processes(limit=args.limit)
            if as_json:
                _print_json([p.to_dict() for p in procs])
            else:
                print(f"{'PID':>8}  {'NAME':<24}  {'RSS':>10}  {'STATUS'}")
                for p in procs:
                    rss_str = _format_bytes(p.memory_rss_bytes) if p.memory_rss_bytes is not None else "N/A"
                    print(f"{p.pid:>8}  {p.name[:24]:<24}  {rss_str:>10}  {p.status}")
            return 0

        if command in ("apps", "discover"):
            apps = monitor.applications()
            action = getattr(args, "action", "list")
            if command == "apps" and action == "inspect":
                target = getattr(args, "target", None)
                if not target:
                    print("Usage: serverpulse-py apps inspect <id>", file=sys.stderr)
                    return 2
                match = next((a for a in apps if a.id == target), None)
                if match is None:
                    print(f"Application {target} not found", file=sys.stderr)
                    return 1
                if as_json:
                    _print_json(match.to_dict())
                else:
                    print(f"ID: {match.id} | Name: {match.name} | Runtime: {match.runtime}")
                    print(f"PID: {match.pid} | Confidence: {match.confidence}")
                return 0

            if as_json:
                _print_json([a.to_dict() for a in apps])
            else:
                print(f"{'ID':<20}  {'NAME':<20}  {'RUNTIME':<10}  {'PID':>8}  {'CONFIDENCE'}")
                for a in apps:
                    print(f"{a.id:<20}  {a.name[:20]:<20}  {a.runtime:<10}  {a.pid:>8}  {a.confidence}")
            return 0

        if command == "ports":
            ports = monitor.ports()
            if as_json:
                _print_json([p.to_dict() for p in ports])
            else:
                print(f"{'PROTO':<6}  {'ADDRESS':<20}  {'PORT':>6}  {'PID':>8}  {'PROCESS'}")
                for p in ports:
                    print(
                        f"{p.protocol:<6}  {p.local_address:<20}  {p.port:>6}  "
                        f"{str(p.pid or '-'):>8}  {p.process_name or '-'}"
                    )
            return 0

        if command == "network":
            ifaces = monitor.network()
            if as_json:
                _print_json([i.to_dict() for i in ifaces])
            else:
                print(f"{'INTERFACE':<24}  {'SENT':>12}  {'RECV':>12}")
                for i in ifaces:
                    print(
                        f"{i.interface[:24]:<24}  {_format_bytes(i.bytes_sent):>12}  "
                        f"{_format_bytes(i.bytes_recv):>12}"
                    )
            return 0

        if command == "storage":
            dirs = monitor.storage(path=args.path, limit=args.limit)
            if as_json:
                _print_json([d.to_dict() for d in dirs])
            else:
                print(f"{'SIZE':>12}  {'FILES':>8}  {'PATH'}")
                for d in dirs:
                    print(f"{_format_bytes(d.size_bytes):>12}  {d.file_count:>8}  {d.path}")
            return 0

        if command in ("docker", "pm2", "services"):
            res = getattr(monitor, command)()
            if as_json:
                _print_json(res.to_dict())
            elif not res.available:
                print(f"{res.integration}: unavailable ({res.reason})")
            else:
                print(f"{res.integration}: {len(res.items)} item(s) discovered")
            return 0

        if command == "logs":
            if not args.path:
                print("Usage: serverpulse-py logs --path <file> [--level error] [--limit 100]", file=sys.stderr)
                return 2
            entries = monitor.logs(path=args.path, limit=args.limit, level=args.level, query=args.query)
            if as_json:
                _print_json([e.to_dict() for e in entries])
            else:
                for e in entries:
                    print(f"[{e.level.upper()}] {e.message}")
            return 0

        if command == "dashboard":
            return run_dashboard(
                monitor,
                interval=float(getattr(args, "interval", 2.0)),
                no_color=bool(getattr(args, "no_color", False)),
            )

        if command == "health":
            h = monitor.health()
            if as_json:
                _print_json(h.to_dict())
            else:
                print(f"Health: {h.status}")
                for r in h.reasons:
                    print(f"  - {r}")
            return 0

        if command == "alerts":
            items = monitor.alerts()
            if as_json:
                _print_json([a.to_dict() for a in items])
            elif not items:
                print("No active alerts.")
            else:
                for a in items:
                    print(f"[{a.severity.upper()}] {a.message}")
            return 0

        if command == "report":
            sys_info = monitor.system()
            cpu = monitor.cpu()
            mem = monitor.memory()
            disks = monitor.disk()
            h = monitor.health()
            if args.format == "json":
                _print_json(
                    {
                        "system": sys_info.to_dict(),
                        "cpu": cpu.to_dict(),
                        "memory": mem.to_dict(),
                        "disk": [d.to_dict() for d in disks],
                        "health": h.to_dict(),
                    }
                )
            else:
                print(generate_markdown_report(sys_info, cpu, mem, disks, h), end="")
            return 0

        if command == "export":
            cpu = monitor.cpu()
            mem = monitor.memory()
            disks = monitor.disk()
            if args.format == "prometheus":
                print(export_prometheus(cpu, mem, disks), end="")
            elif args.format == "csv":
                print(export_csv(cpu, mem, disks), end="")
            else:
                _print_json(
                    {
                        "cpu": cpu.to_dict(),
                        "memory": mem.to_dict(),
                        "disk": [d.to_dict() for d in disks],
                    }
                )
            return 0

        parser.print_help()
        return 2
    finally:
        monitor.close()
