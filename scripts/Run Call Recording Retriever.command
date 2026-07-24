#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR"
if [ -f ".venv/bin/activate" ]; then
  source ".venv/bin/activate"
fi
call-recording-retriever --help
printf '\nPress Enter to close...'
read -r
