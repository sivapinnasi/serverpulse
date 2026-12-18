# ServerPulse Architecture

ServerPulse is organized into 6 logical layers:

1. **CLI Interface**: Command parsing, formatting, and exit codes.
2. **Application Core**: Orchestration, collector lifecycle, and health evaluation.
3. **Collectors**: Independent OS-level collectors (CPU, memory, disk, processes, system).
4. **Discovery Engine**: Process identification, runtime detection, and application grouping.
5. **Storage Engine**: Local SQLite historical metrics and registry.
6. **Output & Export Engine**: Terminal, JSON, CSV, Prometheus, and Markdown.
