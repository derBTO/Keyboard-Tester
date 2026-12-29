#!/bin/sh
# Startet Keyboard Tester aus dem Quelltext. Richtet beim ersten Mal .venv ein.
set -e
cd "$(dirname "$0")"
if [ ! -f .venv/ready ]; then
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || {
        echo "Python 3.10 oder neuer wird benötigt: https://www.python.org/downloads/" >&2
        exit 1
    }
    python3 -m venv .venv
    .venv/bin/python -m pip install -e .
    touch .venv/ready
fi
exec .venv/bin/python -m keyboard_tester
