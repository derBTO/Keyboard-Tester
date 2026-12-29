#!/bin/sh
# Starts Keyboard Tester from source. Sets up .venv on the first run.
set -e
cd "$(dirname "$0")"
if [ ! -f .venv/ready ]; then
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || {
        echo "Python 3.10 or newer is required: https://www.python.org/downloads/" >&2
        exit 1
    }
    python3 -m venv .venv
    .venv/bin/python -m pip install -e .
    touch .venv/ready
fi
exec .venv/bin/python -m keyboard_tester
