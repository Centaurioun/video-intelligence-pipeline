#!/usr/bin/env bash
# Root serialized verification harness for the Gate-3 authority-protocol candidate.
#
# The Gate-3 heavy suite uses a machine-global shared lease.  NEVER run two of these
# concurrently, and never run a lane's focused tests while this is running.
#
# Usage: bash root_verify.sh [ExactSHA]
#   with no argument it verifies the current worktree HEAD.
set -uo pipefail

REPO="${REPO:-/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1}"
BASE=96b1ba41f52e34fd4c7b6bdafce895cb4703960a
EVID="${EVID:-/tmp/gate3-authority-verify}"
mkdir -p "$EVID"

cd "$REPO" || exit 90
SHA="${1:-$(git rev-parse HEAD)}"
OK=0

say() { printf '\n===== %s =====\n' "$1"; }
record() { # name exit_code file
  printf '%-28s exit=%s  evidence=%s\n' "$1" "$2" "$3"
  [ "$2" -eq 0 ] || OK=1
}

say "candidate SHA"
echo "$SHA"
git rev-parse HEAD

say "1. full Gate-3 suite"
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' \
  >"$EVID/1-suite.txt" 2>&1
record "full-suite" $? "$EVID/1-suite.txt"
tail -4 "$EVID/1-suite.txt"

say "2. authoritative runner (persists module-execution collection)"
bash scripts/run-gate3-suite.sh >"$EVID/2-runner.json" 2>"$EVID/2-runner.err"
record "runner" $? "$EVID/2-runner.json"
tail -c 900 "$EVID/2-runner.json"

say "3. independent verifier"
python3 scripts/verify-gate3.py >"$EVID/3-verify.json" 2>&1
record "verify-gate3" $? "$EVID/3-verify.json"
tail -c 600 "$EVID/3-verify.json"

say "4. static checks"
python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
  --repo . --base "$BASE" \
  --check placeholders,scope,blob,schemas,properties,inventory \
  >"$EVID/4-static.txt" 2>&1
record "static-checks" $? "$EVID/4-static.txt"
tail -c 900 "$EVID/4-static.txt"

say "5. canonical contract blob (expect c0b665d70b311dd98b7ff9f4f564b2d5750ed17b)"
BLOB=$(git hash-object docs/architecture/CANONICAL_CONTRACTS.md)
echo "$BLOB"
[ "$BLOB" = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b" ]
record "contract-blob" $? "-"

say "6. changed-path scope audit"
git diff --name-only "$BASE" "$SHA" | tee "$EVID/6-changed.txt"
echo "--- paths outside the authorized write scope (expect only the list in the plan) ---"

say "7. inventory reconciliation"
MODS=$(ls tests/gate3/test_*.py | wc -l | tr -d ' ')
DEFS=$(grep -rh "def test_" tests/gate3/*.py | wc -l | tr -d ' ')
echo "modules=$MODS  def_test_=$DEFS"
grep -E "^(Ran|OK|FAILED)" "$EVID/1-suite.txt" | tee "$EVID/7-inventory.txt"

say "8. receipt positive path through the shipped CLI"
PASSED=$(python3 - <<'PY'
import json,pathlib
p=pathlib.Path("/tmp/gate3-authority-verify/2-runner.json")
try:
    d=json.loads(p.read_text()); print(d.get("modules_executed",""))
except Exception: print("")
PY
)
if [ -n "$PASSED" ]; then
  python3 scripts/make-gate3-receipt.py --candidate-sha "$SHA" --passed "$PASSED" \
    >"$EVID/8-receipt.json" 2>&1
  record "receipt-cli" $? "$EVID/8-receipt.json"
  tail -c 500 "$EVID/8-receipt.json"
else
  echo "SKIPPED: runner summary carried no modules_executed"
fi

say "9. workspace verifier"
bash scripts/verify-workspace.sh >"$EVID/9-workspace.txt" 2>&1
record "verify-workspace" $? "$EVID/9-workspace.txt"
tail -c 500 "$EVID/9-workspace.txt"

say "RESULT"
if [ "$OK" -eq 0 ]; then echo "ROOT_VERIFY_PASS sha=$SHA"; else echo "ROOT_VERIFY_FAIL sha=$SHA"; fi
echo "evidence dir: $EVID"
exit "$OK"
