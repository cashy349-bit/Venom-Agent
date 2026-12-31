#!/data/data/com.termux/files/usr/bin/bash
set -eu
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then exec .venv/bin/python run.py --no-browser; fi
exec python run.py --no-browser
