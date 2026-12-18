"""Network interface and listening port collectors."""

import socket

import psutil

from serverpulse.models.network import NetworkInterfaceMetrics, PortInfo


def collect_ports() -> list[PortInfo]:
    """Collect listening TCP/UDP ports and associated processes."""
    ports: list[PortInfo] = []
    proc_names: dict[int, str] = {}

    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError, OSError, RuntimeError):
        return ports

    for c in conns:
        if c.status not in ("LISTEN", "NONE", "") and c.type == socket.SOCK_STREAM:
            continue
        if not c.laddr:
            continue

        proto = "tcp" if c.type == socket.SOCK_STREAM else "udp"
        pid = c.pid
        pname: str | None = None
        if pid is not None:
            if pid not in proc_names:
                try:
                    proc_names[pid] = psutil.Process(pid).name()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    proc_names[pid] = "unknown"
            pname = proc_names[pid]

        ports.append(
            PortInfo(
                protocol=proto,
                local_address=str(c.laddr.ip),
                port=int(c.laddr.port),
                pid=pid,
                process_name=pname,
                status=str(c.status or "LISTEN"),
            )
        )

    ports.sort(key=lambda p: (p.port, p.protocol))
    return ports


def collect_network_interfaces() -> list[NetworkInterfaceMetrics]:
    """Collect per-interface network I/O counters."""
    counters = psutil.net_io_counters(pernic=True)
    results: list[NetworkInterfaceMetrics] = []
    for name, stats in counters.items():
        results.append(
            NetworkInterfaceMetrics(
                interface=name,
                bytes_sent=int(stats.bytes_sent),
                bytes_recv=int(stats.bytes_recv),
                packets_sent=int(stats.packets_sent),
                packets_recv=int(stats.packets_recv),
                errin=int(stats.errin),
                errout=int(stats.errout),
            )
        )
    return results
