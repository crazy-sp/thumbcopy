#!/usr/bin/env bash
# macOS / Linux shortcut for setup.py (Windows: py -3 setup.py)
set -e
cd "$(dirname "$0")"
exec "${PYTHON:-python3}" setup.py "$@"
