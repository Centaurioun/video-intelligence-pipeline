#!/usr/bin/env bash
# Offline RED/GREEN chronology verification for Gate-0 D-1 Lane A (P-08).
#
# Checks out every slice commit in this lane's history inside the lane worktree,
# runs that slice's targeted test file(s) with the local venv, and classifies the
# result.  A RED commit must fail with an expected signature (collection error for
# an import-level RED, assertion failure for a behavioural RED); a GREEN commit
# must pass its own targeted tests.  The worktree is restored on exit.
#
# No network, no declared source access, no model load: only pytest over tests.
set -u

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PYTHON="${PYTHON:-/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python}"
BASE="8808b3de5ea914526833276a0e3fb29439c14ab9"
cd "$REPO" || exit 2

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "FATAL: tracked worktree changes present; refusing to check out commits" >&2
  exit 2
fi

ORIGINAL_REF="$(git symbolic-ref -q --short HEAD || git rev-parse HEAD)"
restore() { git checkout -q "$ORIGINAL_REF" 2>/dev/null || true; }
trap restore EXIT INT TERM

S1_FILES="tests/gate0/unit/test_authorized_local_d1_refusal.py"
S2_FILES="tests/gate0/media/test_authorized_local_d1_declaration.py"
S3_FILES="tests/gate0/unit/test_authorized_local_d1_label_seams.py"
S4_FILES="tests/gate0/unit/test_authorized_local_d1_model_seam.py"
S5_FILES="$S2_FILES"
S6_FILES="$S3_FILES"
S7_FILES="$S3_FILES $S4_FILES"
S8_FILES="$S3_FILES"
S9_FILES="$S2_FILES"
S10_FILES="$S2_FILES"

failures=0
printf '%-11s %-5s %-6s %-3s %-7s %-7s %-18s %s\n' SHA SLICE KIND RC PASSED FAILED SIGNATURE VERDICT

for sha in $(git rev-list --reverse --topo-order "$BASE..HEAD"); do
  subject="$(git log -1 --format=%s "$sha")"
  slice=""; kind=""; files=""
  # NOTE: S10 must precede S1 — the S1 glob would otherwise match
  # "RED - S10"/"GREEN - S10" first.
  case "$subject" in
    *"RED - S10"*)  slice=S10; kind=RED;  files="$S10_FILES" ;;
    *"GREEN - S10"*) slice=S10; kind=GREEN; files="$S10_FILES" ;;
    *"RED - S1"*)   slice=S1; kind=RED;   files="$S1_FILES" ;;
    *"GREEN - S1"*) slice=S1; kind=GREEN; files="$S1_FILES" ;;
    *"RED - S2"*)   slice=S2; kind=RED;   files="$S2_FILES" ;;
    *"GREEN - S2"*) slice=S2; kind=GREEN; files="$S2_FILES" ;;
    *"RED - S3"*)   slice=S3; kind=RED;   files="$S3_FILES" ;;
    *"GREEN - S3"*) slice=S3; kind=GREEN; files="$S3_FILES" ;;
    *"RED - S4"*)   slice=S4; kind=RED;   files="$S4_FILES" ;;
    *"GREEN - S4"*) slice=S4; kind=GREEN; files="$S4_FILES" ;;
    *"RED - S5"*)   slice=S5; kind=RED;   files="$S5_FILES" ;;
    *"GREEN - S5"*) slice=S5; kind=GREEN; files="$S5_FILES" ;;
    *"RED - S6"*)   slice=S6; kind=RED;   files="$S6_FILES" ;;
    *"GREEN - S6"*) slice=S6; kind=GREEN; files="$S6_FILES" ;;
    *"RED - S7"*)   slice=S7; kind=RED;   files="$S7_FILES" ;;
    *"GREEN - S7"*) slice=S7; kind=GREEN; files="$S7_FILES" ;;
    *"RED - S8"*)   slice=S8; kind=RED;   files="$S8_FILES" ;;
    *"GREEN - S8"*) slice=S8; kind=GREEN; files="$S8_FILES" ;;
    *"RED - S9"*)   slice=S9; kind=RED;   files="$S9_FILES" ;;
    *"GREEN - S9"*) slice=S9; kind=GREEN; files="$S9_FILES" ;;
    *) continue ;;
  esac
  git checkout -q --detach "$sha" || { echo "FATAL: checkout $sha failed" >&2; exit 2; }
  output="$(PYTHONPATH=src:experiments:scripts "$PYTHON" -m pytest $files -q 2>&1)"
  rc=$?
  passed="$(printf '%s\n' "$output" | grep -oE '[0-9]+ passed' | tail -1 | grep -oE '[0-9]+')"
  failed="$(printf '%s\n' "$output" | grep -oE '[0-9]+ failed' | tail -1 | grep -oE '[0-9]+')"
  passed="${passed:-0}"; failed="${failed:-0}"
  if [ "$rc" -eq 0 ]; then
    signature=PASS
  elif printf '%s\n' "$output" | grep -qE 'errors during collection|ImportError|cannot import name'; then
    signature=COLLECTION_ERROR
  else
    signature=ASSERTION_FAILURE
  fi
  verdict=EXPECTED
  if [ "$kind" = GREEN ] && { [ "$rc" -ne 0 ] || [ "$failed" -ne 0 ]; }; then
    verdict=UNEXPECTED; failures=$((failures + 1))
  fi
  if [ "$kind" = RED ] && [ "$signature" = PASS ]; then
    verdict=UNEXPECTED; failures=$((failures + 1))
  fi
  printf '%-11s %-5s %-6s %-3s %-7s %-7s %-18s %s\n' \
    "$(git rev-parse --short "$sha")" "$slice" "$kind" "$rc" "$passed" "$failed" "$signature" "$verdict"
done

restore
trap - EXIT INT TERM
if [ "$failures" -ne 0 ]; then
  echo "CHRONOLOGY FAILURES: $failures" >&2
  exit 1
fi
echo "CHRONOLOGY OK: every GREEN commit passes its slice tests; every RED commit fails with an expected signature"
