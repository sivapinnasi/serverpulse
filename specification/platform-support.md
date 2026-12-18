# ServerPulse Platform Support

## Priority Targets (v1)

- **Primary**: Ubuntu 22.04+, Ubuntu 24.04+, Debian 12+
- **Secondary**: Other compatible Linux distributions
- **Adapters**: Windows 11 / Windows Server, macOS

## Capability Detection

If a metric is unavailable on a platform (e.g., POSIX load average on Windows, or restricted `/proc` entries), collectors must set `available: false`, `value: null`, and provide a `reason` string. Never fabricate zero values.
