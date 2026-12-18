"""Optional local integrations (Docker, PM2, systemd)."""

from serverpulse.integrations.providers import (
    IntegrationResult,
    collect_docker_containers,
    collect_pm2_apps,
    collect_systemd_services,
)

__all__ = [
    "IntegrationResult",
    "collect_docker_containers",
    "collect_pm2_apps",
    "collect_systemd_services",
]
