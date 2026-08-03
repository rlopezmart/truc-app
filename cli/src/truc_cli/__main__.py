"""Punt d'entrada de `python -m truc_cli`."""

import sys

from truc_cli.main import main

if __name__ == "__main__":
    sys.exit(main())
