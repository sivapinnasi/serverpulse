"""Module entry point for `python -m serverpulse`."""

import sys

from serverpulse.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
