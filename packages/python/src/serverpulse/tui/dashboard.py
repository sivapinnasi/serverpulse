"""Interactive terminal dashboard for ServerPulse (Python)."""

import sys
import time

from serverpulse.constants import VERSION
from serverpulse.core.monitor import ServerPulse

VIEWS = ("Overview", "Applications", "Processes", "Ports", "Storage")


def render_dashboard_frame(
    monitor: ServerPulse,
    view_index: int = 0,
    paused: bool = False,
    no_color: bool = False,
) -> str:
    """Render a single dashboard frame as a string."""
    sys_info = monitor.system()
    cpu = monitor.cpu(interval=0.05)
    mem = monitor.memory()
    disks = monitor.disk()

    bold = "" if no_color else "\x1b[1m"
    green = "" if no_color else "\x1b[32m"
    amber = "" if no_color else "\x1b[33m"
    red = "" if no_color else "\x1b[31m"
    reset = "" if no_color else "\x1b[0m"

    def color_pct(pct: float) -> str:
        if pct >= 90:
            return f"{red}{pct:.1f}%{reset}"
        if pct >= 75:
            return f"{amber}{pct:.1f}%{reset}"
        return f"{green}{pct:.1f}%{reset}"

    view_name = VIEWS[view_index % len(VIEWS)]
    status_tag = " [PAUSED]" if paused else ""
    lines = [
        f"{bold}ServerPulse {VERSION}{reset} | {sys_info.hostname} ({sys_info.os_name}) | View: {bold}{view_name}{reset}{status_tag}",
        "-" * 78,
        f"CPU: {color_pct(cpu.overall_percent)} | RAM: {color_pct(mem.percent)} | Cores: {sys_info.cpu_cores_logical}",
        "-" * 78,
    ]

    if view_name == "Overview":
        for d in disks[:4]:
            lines.append(f"Disk {d.mountpoint:<10} {color_pct(d.percent)}")
        apps = monitor.applications(limit=50)
        lines.append(f"\nDiscovered Applications: {len(apps)}")
        for a in apps[:5]:
            lines.append(f"  {a.name:<20} {a.runtime:<10} PID {a.pid}")
    elif view_name == "Applications":
        apps = monitor.applications(limit=50)
        lines.append(f"{'NAME':<22} {'RUNTIME':<10} {'PID':>8} {'CONFIDENCE'}")
        for a in apps[:15]:
            lines.append(f"{a.name[:22]:<22} {a.runtime:<10} {a.pid:>8} {a.confidence}")
    elif view_name == "Processes":
        procs = monitor.processes(limit=15)
        lines.append(f"{'PID':>8} {'NAME':<24} {'RSS (MB)':>10} {'STATUS'}")
        for p in procs:
            rss_mb = f"{(p.memory_rss_bytes or 0) / (1024 * 1024):.1f}"
            lines.append(f"{p.pid:>8} {p.name[:24]:<24} {rss_mb:>10} {p.status}")
    elif view_name == "Ports":
        ports = monitor.ports()
        lines.append(f"{'PROTO':<6} {'ADDRESS':<20} {'PORT':>6} {'PID':>8}")
        for pt in ports[:15]:
            lines.append(f"{pt.protocol:<6} {pt.local_address:<20} {pt.port:>6} {str(pt.pid or '-'):>8}")
    elif view_name == "Storage":
        dirs = monitor.storage(path=".", limit=10)
        lines.append(f"{'SIZE (MB)':>12} {'FILES':>8} {'PATH'}")
        for d in dirs:
            mb = d.size_bytes / (1024 * 1024)
            lines.append(f"{mb:>12.2f} {d.file_count:>8} {d.path}")

    lines.append("-" * 78)
    lines.append("Keys: [1-5] Views | [R] Refresh | [P] Pause | [Q] Quit")
    return "\n".join(lines)


def run_dashboard(
    monitor: ServerPulse,
    interval: float = 2.0,
    no_color: bool = False,
) -> int:
    """Run the interactive terminal dashboard, or print one frame if non-TTY."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(render_dashboard_frame(monitor, view_index=0, no_color=no_color))
        return 0

    view_index = 0
    paused = False
    sys.stdout.write("\x1b[?1049h\x1b[?25l")
    sys.stdout.flush()
    try:
        while True:
            if not paused:
                frame = render_dashboard_frame(monitor, view_index=view_index, paused=paused, no_color=no_color)
                sys.stdout.write("\x1b[H\x1b[J" + frame)
                sys.stdout.flush()
            time.sleep(max(0.2, interval))
    except KeyboardInterrupt:
        return 0
    finally:
        sys.stdout.write("\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
