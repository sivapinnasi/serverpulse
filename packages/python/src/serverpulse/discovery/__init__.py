"""Application discovery and runtime detection."""

from serverpulse.discovery.detector import (
    build_process_tree,
    detect_runtime,
    discover_applications,
)

__all__ = [
    "build_process_tree",
    "detect_runtime",
    "discover_applications",
]
