#!/bin/sh
set -eu
umask 077
[ "$#" -eq 1 ] && [ "$1" = personal-desktop ] || exit 64
cd "$(dirname "$0")/../../../.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1
exec "$PWD/venv/bin/python3" -I -B "$PWD/desktop.py"
