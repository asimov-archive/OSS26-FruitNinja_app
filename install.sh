#!/bin/sh
set -e
cd "$(dirname "$0")"

VERCHECK='import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 13))'
PY="$PYTHON"
if [ -z "$PY" ]; then
    for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
        if command -v "$c" >/dev/null 2>&1 && "$c" -c "$VERCHECK" >/dev/null 2>&1; then PY="$c"; break; fi
    done
fi

if [ -z "$PY" ] || ! "$PY" -c "$VERCHECK" >/dev/null 2>&1; then
    echo "Python 3.10-3.13 is required (Pygame has no build for 3.14+ yet)."
    echo "Install Python 3.12 from https://www.python.org/downloads/"
    echo "or run: PYTHON=/path/to/python3 sh install.sh"
    exit 1
fi
echo "Using Python: $PY"

if [ -x .venv/bin/python ] && ! .venv/bin/python -c "$VERCHECK" >/dev/null 2>&1; then
    echo ".venv uses a Python version outside 3.10-3.13. Recreating it ..."
    rm -rf .venv
fi
if [ ! -x .venv/bin/python ]; then
    echo "Creating virtual environment in .venv ..."
    if ! "$PY" -m venv .venv; then
        echo "Could not create .venv. On Debian/Ubuntu: sudo apt install python3-venv"
        exit 1
    fi
fi

TARGET="."
case "$1" in
    [dD][eE][vV]) TARGET=".[test]" ;;
esac

.venv/bin/python -m pip install --upgrade pip
# FingerReader(finger-reader-lib)는 pyproject.toml에 고정한 PyPI 0.2.0 버전으로 함께 설치된다
.venv/bin/python -m pip install -e "$TARGET"

echo
echo "Done. Start the game with: sh play.sh"
