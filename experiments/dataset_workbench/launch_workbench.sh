#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

PROFILE="ballet_v2"
PORT="8765"
WORKSPACE="${VIP_WORKBENCH_DIR:-${HOME}/vip_workbench/ballet_workbench}"
OPEN_BROWSER=1
INIT_ONLY=0

usage() {
  cat <<'EOF'
VIP Dataset Workbench Launcher (Loopback Only)

Usage:
  launch_workbench.sh [options]

Options:
  --workspace <dir>   Persistent workspace directory (default: ~/vip_workbench/ballet_workbench)
  --demo              Use separate synthetic demo workspace (~/vip_workbench/synthetic_demo)
  --profile <name>    Domain profile for first-time init (default: ballet_v2)
  --port <port>       Loopback port on 127.0.0.1 (default: 8765)
  --no-open           Do not open browser automatically
  --init-only         Initialize workspace if missing and exit without starting server
  -h, --help          Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace)
      WORKSPACE="$2"
      shift 2
      ;;
    --demo)
      WORKSPACE="${HOME}/vip_workbench/synthetic_demo"
      shift
      ;;
    --profile)
      PROFILE="$2"
      shift 2
      ;;
    --port)
      PORT="$2"
      shift 2
      ;;
    --no-open)
      OPEN_BROWSER=0
      shift
      ;;
    --init-only)
      INIT_ONLY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

PYTHON_BIN=""
if [[ -n "${VIP_WORKBENCH_PYTHON:-}" ]] && [[ -x "${VIP_WORKBENCH_PYTHON}" ]]; then
  PYTHON_BIN="${VIP_WORKBENCH_PYTHON}"
elif [[ -x "/Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python" ]]; then
  PYTHON_BIN="/Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
else
  echo "ERROR: No compatible Python 3 interpreter found." >&2
  exit 1
fi

if ! "${PYTHON_BIN}" -c "import PIL" >/dev/null 2>&1; then
  echo "ERROR: Pillow (PIL) is required in ${PYTHON_BIN} (no auto-install performed)." >&2
  exit 1
fi

export PYTHONPATH="${REPO_ROOT}/experiments:${REPO_ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}"

if [[ ! -f "${WORKSPACE}/workbench.sqlite" ]]; then
  echo "Initializing new workspace at: ${WORKSPACE} (profile: ${PROFILE})"
  "${PYTHON_BIN}" -m dataset_workbench.cli init --workspace "${WORKSPACE}" --profile "${PROFILE}"
else
  echo "Using existing workspace at: ${WORKSPACE}"
fi

if [[ "${INIT_ONLY}" -eq 1 ]]; then
  exit 0
fi

URL="http://127.0.0.1:${PORT}/"
echo "Starting VIP Dataset Workbench at: ${URL}"

if [[ "${OPEN_BROWSER}" -eq 1 ]] && command -v open >/dev/null 2>&1; then
  (sleep 1 && open "${URL}") >/dev/null 2>&1 &
fi

exec "${PYTHON_BIN}" -m dataset_workbench.cli serve --workspace "${WORKSPACE}" --host 127.0.0.1 --port "${PORT}"
