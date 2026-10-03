#!/bin/sh
set -eu

# Orchestration boundary: this entry point verifies a pre-produced synthetic
# receipt. It never signs, launches, or claims to execute a native app.
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  echo "usage: $0 RECEIPT.json [REPEAT_RECEIPT.json]" >&2
  exit 64
fi

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export PYTHONPATH="$repo_root/src${PYTHONPATH:+:$PYTHONPATH}"
if [ "$#" -eq 2 ]; then
  exec python3 "$repo_root/scripts/verify-stage-b-sandbox.py" "$1" --repeat-receipt "$2"
fi
exec python3 "$repo_root/scripts/verify-stage-b-sandbox.py" "$1"
