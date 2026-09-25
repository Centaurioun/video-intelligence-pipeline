#!/usr/bin/env bash
# Root-L changed-path / write-scope audit (root-owned, T11 proof step).
#
# Proves every path Root L changed lies inside the exact authorized Root-L write
# domain, and that every explicitly read-only surface is byte-identical to the
# Root-L base anchor.
#
# Usage: bash .orchestration/.../goals/root-l/scope_audit.sh [BASE_SHA] [HEAD_SHA]
set -uo pipefail

BASE="${1:-0c76c8fc7bc59985da4ab732fd64b9b3305cec9f}"
HEAD="${2:-HEAD}"
ROOTL_DIR=".orchestration/software-architecture-completion-20260925-v1/goals/root-l"
FAIL=0

say() { printf '%s\n' "$*"; }

say "=== ROOT-L SCOPE AUDIT ==="
say "BASE=$BASE  HEAD=$HEAD"

changed=$(git diff --name-only "$BASE..$HEAD" | sort)
if [ -z "$changed" ]; then
  say "CHANGED_PATHS=NONE"
  changed=""
fi
say "--- changed paths ---"
printf '%s\n' "$changed"

say ""
say "--- classification ---"
unauthorized=""
while IFS= read -r p; do
  [ -z "$p" ] && continue
  case "$p" in
    src/gate2/*|schemas/gate2/*|tests/gate2/*) cls="AUTHORIZED_GATE2" ;;
    .orchestration/software-architecture-completion-20260925-v1/goals/root-l/*) cls="AUTHORIZED_ROOTL_STATE" ;;
    experiments/persistent_local_index/indexer.py|\
    experiments/persistent_local_index/storage.py|\
    experiments/persistent_local_index/model_space.py|\
    experiments/persistent_local_index/tests/test_indexer.py|\
    experiments/persistent_local_index/tests/test_storage.py|\
    experiments/persistent_local_index/tests/test_model_space.py) cls="AUTHORIZED_DEF4_AMENDMENT" ;;
    tests/vip_fvs/adversarial/test_k_resume_determinism.py) cls="AUTHORIZED_L2_R1_XFAIL_FILE" ;;
    config/gate2/*) cls="AUTHORIZED_GATE2_CONFIG_IF_JUSTIFIED" ;;
    *) cls="UNAUTHORIZED"; unauthorized="${unauthorized}${p}"$'\n' ;;
  esac
  printf '  %-42s %s\n' "$cls" "$p"
done <<< "$changed"
say ""
if [ -n "$unauthorized" ]; then
  say "SCOPE_AUDIT=FAIL"
  say "unauthorized paths:"
  printf '%s' "$unauthorized"
  FAIL=1
else
  say "SCOPE_AUDIT=PASS (every changed path is inside the authorized Root-L write domain)"
fi

say ""
say "--- read-only surface integrity vs base ---"
readonly_groups=(
  "src/vip_fvs"
  "experiments/persistent_local_index/search.py"
  "experiments/persistent_local_index/cli.py"
  "experiments/persistent_local_index/embedding.py"
  "experiments/persistent_local_index/local_model.py"
  "experiments/persistent_local_index/media.py"
  "experiments/persistent_local_index/model_space.py"
  "experiments/persistent_local_index/tests/test_search.py"
  "experiments/persistent_local_index/tests/test_cli_e2e.py"
  "experiments/persistent_local_index/tests/test_source_lifecycle.py"
  "experiments/persistent_local_index/tests/test_search_materialization.py"
  "experiments/persistent_local_index/tests/test_media_pts.py"
  "experiments/persistent_local_index/tests/test_model_space.py"
  "experiments/persistent_local_index/tests/test_local_model.py"
  "experiments/persistent_local_index/tests/test_embedding.py"
  "experiments/persistent_local_index/tests/conftest.py"
  "experiments/persistent_local_index/tests/__init__.py"
  "src/gate0"
  "src/gate1"
  "src/gate3"
  "scripts/verify-workspace.sh"
  "docs"
  "schemas/gate0"
  "schemas/vip_fvs"
)
for g in "${readonly_groups[@]}"; do
  if git cat-file -e "$BASE:$g" 2>/dev/null || git ls-tree -r --name-only "$BASE" -- "$g" | grep -q .; then
    d=$(git diff --name-only "$BASE..$HEAD" -- "$g")
    if [ -n "$d" ]; then
      # The Root-G protected surfaces and Root-H verifier are inside src/vip_fvs
      # and scripts/; the DEF-4 amendment covers only four persistent-index paths,
      # so any src/vip_fvs or scripts change is a hard failure.
      case "$g" in
        src/vip_fvs)
          say "  READONLY_VIOLATION $g"; printf '%s\n' "$d" | sed 's/^/      /'; FAIL=1 ;;
        experiments/persistent_local_index/search.py|experiments/persistent_local_index/cli.py|experiments/persistent_local_index/tests/test_search.py|experiments/persistent_local_index/tests/test_cli_e2e.py|experiments/persistent_local_index/tests/test_source_lifecycle.py)
          say "  READONLY_VIOLATION $g"; printf '%s\n' "$d" | sed 's/^/      /'; FAIL=1 ;;
        *)
          say "  changed $g"; printf '%s\n' "$d" | sed 's/^/      /' ;;
      esac
    fi
  fi
done
say ""
say "--- Root-G protected surfaces (explicit) ---"
for f in src/vip_fvs/real_source_service.py src/vip_fvs/real_plan.py src/vip_fvs/review_bundle.py; do
  if git diff --quiet "$BASE..$HEAD" -- "$f"; then say "  UNCHANGED $f"; else say "  MODIFIED  $f"; FAIL=1; fi
done
say "--- Root-H verifier (explicit) ---"
if git diff --quiet "$BASE..$HEAD" -- scripts/verify-workspace.sh; then say "  UNCHANGED scripts/verify-workspace.sh"; else say "  MODIFIED  scripts/verify-workspace.sh"; FAIL=1; fi
say "--- Root-K interface digest tool (explicit) ---"
if git diff --quiet "$BASE..$HEAD" -- .orchestration/software-architecture-completion-20260925-v1/goals/root-k; then
  say "  UNCHANGED root-k goal state"
else
  say "  MODIFIED  root-k goal state"; FAIL=1
fi

say ""
say "--- canonical main unchanged ---"
main_sha=$(git rev-parse origin/main)
if [ "$main_sha" = "72c71b7474968fa2dc88ecf9145489226a4cc986" ]; then
  say "  MAIN_MUTATED=NO (origin/main=$main_sha)"
else
  say "  MAIN_DRIFTED origin/main=$main_sha (expected 72c71b7474968fa2dc88ecf9145489226a4cc986)"
  FAIL=1
fi

say ""
say "--- forbidden artifact audit (media / weights / sqlite / caches in changed set) ---"
bad=$(printf '%s\n' "$changed" | grep -E '\.(mp4|mov|mkv|avi|wav|mp3|f32|bin|pt|pth|safetensors|onnx|sqlite|sqlite3|db)$|(^|/)\.venv/|__pycache__|\.pyc$' || true)
if [ -n "$bad" ]; then say "  FORBIDDEN_ARTIFACTS:"; printf '%s\n' "$bad" | sed 's/^/      /'; FAIL=1; else say "  none"; fi

say ""
if [ "$FAIL" -eq 0 ]; then say "ROOT_L_SCOPE_AUDIT=PASS"; else say "ROOT_L_SCOPE_AUDIT=FAIL"; fi
exit "$FAIL"
