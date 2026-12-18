"""Optional local integrations for Docker, PM2, and systemd."""

import json
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class IntegrationResult:
    """Standard wrapper for optional integration output."""

    integration: str
    available: bool
    reason: str | None
    items: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def collect_docker_containers() -> IntegrationResult:
    """Discover local Docker containers if Docker CLI/daemon is available."""
    if not shutil.which("docker"):
        return IntegrationResult(
            integration="docker",
            available=False,
            reason="docker CLI not found in PATH",
            items=[],
        )
    try:
        proc = subprocess.run(
            ["docker", "ps", "-a", "--format", "{{json .}}"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            return IntegrationResult(
                integration="docker",
                available=False,
                reason=proc.stderr.strip() or "docker daemon unavailable",
                items=[],
            )
        items = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        return IntegrationResult(integration="docker", available=True, reason=None, items=items)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return IntegrationResult(integration="docker", available=False, reason=str(exc), items=[])


def collect_pm2_apps() -> IntegrationResult:
    """Discover local PM2-managed applications if PM2 is available."""
    pm2_bin = shutil.which("pm2")
    if not pm2_bin:
        return IntegrationResult(
            integration="pm2",
            available=False,
            reason="pm2 CLI not found in PATH",
            items=[],
        )
    try:
        proc = subprocess.run(
            [pm2_bin, "jlist"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            return IntegrationResult(
                integration="pm2",
                available=False,
                reason=proc.stderr.strip() or "pm2 jlist failed",
                items=[],
            )
        parsed = json.loads(proc.stdout or "[]")
        items = parsed if isinstance(parsed, list) else []
        return IntegrationResult(integration="pm2", available=True, reason=None, items=items)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return IntegrationResult(integration="pm2", available=False, reason=str(exc), items=[])


def collect_systemd_services() -> IntegrationResult:
    """Discover local systemd services on Linux."""
    if os.name == "nt" or not shutil.which("systemctl"):
        return IntegrationResult(
            integration="systemd",
            available=False,
            reason="systemctl not available on this platform",
            items=[],
        )
    try:
        proc = subprocess.run(
            [
                "systemctl",
                "list-units",
                "--type=service",
                "--all",
                "--no-pager",
                "--output=json",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            return IntegrationResult(
                integration="systemd",
                available=False,
                reason=proc.stderr.strip() or "systemctl failed",
                items=[],
            )
        parsed = json.loads(proc.stdout or "[]")
        items = parsed if isinstance(parsed, list) else []
        return IntegrationResult(integration="systemd", available=True, reason=None, items=items)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return IntegrationResult(integration="systemd", available=False, reason=str(exc), items=[])
