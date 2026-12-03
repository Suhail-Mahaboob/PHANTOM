#!/bin/bash
set -e
cd "$(dirname "$0")"

PYTHON=""
for candidate in python3.12 python3.11 python3.10; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON="$candidate"
    break
  fi
done
if [ -z "$PYTHON" ]; then
  echo "PHANTOM needs Python 3.10, 3.11, or 3.12."
  echo "Install Python 3.12 from https://www.python.org/downloads/ and run this file again."
  read -r -p "Press Enter to close..."
  exit 1
fi

"$PYTHON" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo
echo "PHANTOM setup complete. Launch with: ./run_mac.command"
read -r -p "Press Enter to close..."
