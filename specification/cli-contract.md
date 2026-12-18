# ServerPulse CLI Contract

Both `serverpulse-py` (Python) and `serverpulse` (Node.js) must implement the same CLI commands, flags, exit codes, and JSON output structure.

## Exit Codes

- `0`: Success
- `1`: General runtime / collector error
- `2`: Invalid CLI arguments or configuration

## Common Flags

- `--version`: Print version and exit
- `--help`: Print help and exit
- `--json`: Output machine-readable JSON
- `--no-color`: Disable ANSI color output

## Core Commands (Milestone 1-3)

- `status`: Show host summary (system info, CPU, memory, disk)
- `resources`: Show detailed CPU, memory, and disk metrics
- `cpu`: Show CPU utilization and load average
- `memory`: Show physical and swap memory utilization
- `disk`: Show mounted filesystems / drives and capacity
- `processes`: List running OS processes with PID, name, CPU%, RSS memory
