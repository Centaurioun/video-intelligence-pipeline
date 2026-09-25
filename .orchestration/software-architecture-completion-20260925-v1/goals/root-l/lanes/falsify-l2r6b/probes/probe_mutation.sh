#!/usr/bin/env bash
# Lane falsify-l2r6b: independent reproduction of the root's non-tautology mutation,
# and an OLD-vs-NEW leak-surface comparison for the private-CWD change.
#
# Writes ONLY under /tmp/falsify-l2r6b.  The repository is never modified.
set -u
REPO=/Users/yusuf/Repos/video-intelligence-pipeline
PY=$REPO/.venv/bin/python
BASE=/tmp/falsify-l2r6b/mut
rm -rf "$BASE"; mkdir -p "$BASE"

for variant in old new; do
  tree=$BASE/$variant/experiments
  mkdir -p "$tree"
  cp -R "$REPO/experiments/persistent_local_index" "$tree/"
  rm -rf "$tree/persistent_local_index/__pycache__" "$tree/persistent_local_index/tests/__pycache__"
done

# test file: OLD = base commit 670388d3, NEW = a5037739 (private CWD)
cd "$REPO"
git show 670388d3:experiments/persistent_local_index/tests/test_indexer.py \
  > "$BASE/old/experiments/persistent_local_index/tests/test_indexer.py"
git show a5037739:experiments/persistent_local_index/tests/test_indexer.py \
  > "$BASE/new/experiments/persistent_local_index/tests/test_indexer.py"

# mutation: fully NEUTRALISE the indexer pre-lock guard (pre-L2-R6 shape) in both
# copies only -- never in the repository.
for variant in old new; do
  "$PY" - "$BASE/$variant/experiments/persistent_local_index/indexer.py" <<'PYEOF'
import sys, re
path = sys.argv[1]
src = open(path).read()
needle = """    generation_root = validate_confined_generation_root(
        index_root / "generations", spec.generation_id
    )"""
replacement = """    generation_root = index_root / "generations" / spec.generation_id"""
assert needle in src, "mutation anchor not found"
open(path, "w").write(src.replace(needle, replacement, 1))
print("mutated:", path)
PYEOF
done

echo "=== repository indexer.py untouched after mutation staging ==="
shasum -a 256 "$REPO/experiments/persistent_local_index/indexer.py"

for variant in old new; do
  echo "=== mutation x $variant test design ==="
  PYTHONPATH="$BASE/$variant/experiments:$REPO/src" "$PY" -m pytest \
    "$BASE/$variant/experiments/persistent_local_index/tests/test_indexer.py" \
    -q -p no:cacheprovider -k "fl2d1_index_inputs_prelock_join_creates_no_artifact" \
    2>&1 | tail -4
  echo "EXIT_CODE=${PIPESTATUS[0]}"
done

echo "=== unmutated control x $variant test design (production code restored) ==="
for variant in old new; do
  git -C "$REPO" show a5037739:experiments/persistent_local_index/indexer.py \
    > "$BASE/$variant/experiments/persistent_local_index/indexer.py"
  PYTHONPATH="$BASE/$variant/experiments:$REPO/src" "$PY" -m pytest \
    "$BASE/$variant/experiments/persistent_local_index/tests/test_indexer.py" \
    -q -p no:cacheprovider -k "fl2d1_index_inputs_prelock_join_creates_no_artifact" \
    2>&1 | tail -2
  echo "EXIT_CODE=${PIPESTATUS[0]}"
done
