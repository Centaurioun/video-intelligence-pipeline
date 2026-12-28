#!/bin/sh
set -eu
if [ "$#" -lt 1 ]; then
    echo "Usage: vip-runtime.sh {desktop|mcp|info|personal-desktop|personal-mcp} [application arguments...]" >&2
    exit 64
fi
vip_generated=
if [ "$1" = "--generated-qualification" ]; then
    vip_generated=--generated-qualification
    shift
    [ "$#" -ge 1 ] && [ -n "${VIP_WORKSPACE:-}" ] || exit 64
fi
vip_surface=$1
shift
case "$vip_surface" in
    desktop|mcp|info|personal-desktop|personal-mcp) ;;
    *) echo "Unknown VIP launch surface: $vip_surface" >&2; exit 64 ;;
esac
vip_workspace=${VIP_WORKSPACE:-"$HOME/VIP-Workspace"}
vip_python_file="$vip_workspace/config/python-executable"
vip_launcher_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ ! -r "$vip_python_file" ]; then
    echo "VIP runtime Python is not configured. Set $vip_python_file to the existing compatible interpreter." >&2
    exit 78
fi
IFS= read -r vip_python < "$vip_python_file" || true
if [ -z "${vip_python:-}" ] || [ ! -x "$vip_python" ]; then
    echo "VIP runtime Python is unavailable or not executable: ${vip_python:-<empty>}" >&2
    exit 78
fi
unset PYTHONPATH PYTHONHOME PYTHONSTARTUP PYTHONUSERBASE PYTHONINSPECT
export PYTHONDONTWRITEBYTECODE=1
if [ -n "$vip_generated" ]; then
    exec "$vip_python" -B -E -s "$vip_launcher_dir/vip_runtime/launch.py" "$vip_generated" "$vip_surface" "$@"
fi
exec "$vip_python" -B -E -s "$vip_launcher_dir/vip_runtime/launch.py" "$vip_surface" "$@"
