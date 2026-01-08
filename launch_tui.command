#!/bin/bash
# Double-clickable launcher for the Schedule TUI (macOS)
cd "/Users/chrispeacock/Documents/GitHub/Hi" || exit 1
# Activate virtualenv if present
if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi
# Run the TUI
python Schedule.py
