"""Entry-point script.

Usage examples:
    python main.py list
    python main.py add dog Rex 3 22.5
    python main.py adopt dog-001 "Ann Smith" ann@example.com --garden
    python main.py stats
    python main.py checkup
"""

import sys

from shelter.cli import main

if __name__ == "__main__":
    sys.exit(main())
