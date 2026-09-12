#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
INPUT_ROOT="${INPUT_ROOT:?INPUT_ROOT is required}"
OUTPUT_ROOT="${OUTPUT_ROOT:?OUTPUT_ROOT is required}"
RUN_ID="${RUN_ID:?RUN_ID is required}"
RUN_DIR="$OUTPUT_ROOT/$RUN_ID"
STAGE="${1:?stage is required}"

test -x /usr/bin/bwrap || { echo 'SANDBOX_ATTESTATION' >&2; exit 20; }
test -x /usr/bin/python3.11 || { echo 'SANDBOX_ATTESTATION' >&2; exit 20; }
exec /usr/bin/bwrap --die-with-parent --unshare-net --clearenv --ro-bind "$REPO_ROOT" "$REPO_ROOT" --ro-bind "$INPUT_ROOT" "$INPUT_ROOT" --bind "$OUTPUT_ROOT" "$OUTPUT_ROOT" --dev /dev --proc /proc --ro-bind /usr /usr --ro-bind /lib /lib --ro-bind /lib64 /lib64 --ro-bind /etc/ld.so.cache /etc/ld.so.cache --chdir "$REPO_ROOT" --setenv PATH /usr/bin:/bin --setenv PYTHONNOUSERSITE 1 --setenv GATE0_CHILD_NETWORK_SENTINEL 1 -- /usr/bin/python3.11 -m gate0.cli "$STAGE" --run "$RUN_DIR" --config config/gate0/default.json --input-root "$INPUT_ROOT" --output-root "$OUTPUT_ROOT" --run-id "$RUN_ID"
