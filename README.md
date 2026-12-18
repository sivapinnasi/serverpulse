# ServerPulse

**Complete visibility into every process, application and resource running on your server.**

ServerPulse is a unified, local-first server observability and application intelligence platform. It is available as two independent, feature-equivalent distributions:

- **Python (`serverpulse`)**: `python -m pip install serverpulse` -> CLI: `serverpulse-py` (or `python -m serverpulse`)
- **Node.js (`serverpulse`)**: `npm install -g serverpulse` -> CLI: `serverpulse` (or `spulse`)

## Features (In Progress)

- **Local-First & Read-Only by Default**: No cloud account, external SaaS, or mandatory internet connection.
- **Cross-Language Parity**: Both Python and Node.js packages implement the same schemas, CLI contracts, and collectors independently.
- **Real OS Metrics**: Interval-based CPU utilization, physical/swap memory, disk capacity, system info, and process discovery.
- **Structured Output**: Human-readable terminal tables and machine-readable JSON (`--json`).

## Quick Start

### Python

```bash
cd packages/python
pip install -e ".[dev]"
serverpulse-py --version
serverpulse-py status
serverpulse-py resources --json
```

### Node.js

```bash
cd packages/node
npm install
npm run build
node dist/cli/index.js --version
node dist/cli/index.js status
node dist/cli/index.js resources --json
```

## Monorepo Structure

- `specification/` — Shared JSON schemas, architecture, CLI contract, and platform support docs.
- `packages/python/` — Independent Python 3.10+ implementation.
- `packages/node/` — Independent Node.js 20+ TypeScript implementation.
- `shared/` — Shared schemas, fixtures, and contract tests.

## Author & Organization

Developed by **Pinnasi Siva Kumar**, Quantum Application Developer at **Ojanvu Quantum Labs**.

- **Repository**: https://github.com/sivapinnasi/serverpulse
- **Interactive Docs**: [docs/index.html](docs/index.html) (enable GitHub Pages on `/docs` to host live)

## License

MIT — see [LICENSE](LICENSE).
