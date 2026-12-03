#!/bin/bash
cd "$(dirname "$0")"
if [ ! -f .venv/bin/activate ]; then
  echo "PHANTOM environment not found. Run ./setup_mac.command first."
  read -r -p "Press Enter to close..."
  exit 1
fi
source .venv/bin/activate
python main.py
