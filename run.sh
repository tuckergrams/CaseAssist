#!/usr/bin/env bash
# ───────────────────────────────────────────────────────────
# CaseAssist launcher (macOS / Linux)
# ───────────────────────────────────────────────────────────
# Move into the folder this script lives in, regardless of
# where the user double-clicked it from.
cd "$(dirname "$0")" || exit 1

# Pick whichever Python launcher exists on this machine.
if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "❌ Python is not installed. Install it from https://www.python.org/downloads/"
    read -r -p "Press Enter to close..."
    exit 1
fi

echo "Installing / updating dependencies (quick on subsequent runs)..."
"$PY" -m pip install --quiet flask anthropic python-dotenv

echo
echo "Starting CaseAssist at http://127.0.0.1:5000/"
echo "Press Ctrl+C in this window to stop the server."
echo

"$PY" -u main.py

echo
echo "Server stopped."
read -r -p "Press Enter to close..."