# Security Policy

## Security Architecture

ServerPulse is **local-first** and **read-only by default**:
- No external cloud backend or telemetry uploads.
- No automatic process termination, service restarts, or file deletion.
- Command-line arguments and log lines are sanitized to redact common secret patterns (`--token`, `--api-key`, `password=`, etc.).
- Storage analysis skips symlinks and virtual filesystems (`/proc`, `/sys`, `/dev`).
- Docker socket access is optional and never granted automatically.

## Reporting a Vulnerability

Please report security issues privately to the repository maintainers before opening a public issue.
