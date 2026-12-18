# Contributing to ServerPulse

Thank you for contributing to ServerPulse!

## Development Setup

### Python
```bash
cd packages/python
python -m pip install -e ".[dev]"
pytest
```

### Node.js
```bash
cd packages/node
npm install
npm run build
npm test
```

## Parity Guidelines
Both `packages/python` and `packages/node` must implement the same CLI commands, JSON schemas (`specification/`), and read-only security defaults independently.
