#!/bin/bash
# Lane falsify-l2r6b regression runner. Writes only under the lane dir + /tmp.
cd /Users/yusuf/Repos/video-intelligence-pipeline || exit 99
LANE=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b
LOG=$LANE/logs
export PYTHONPATH=src:experiments
PY=.venv/bin/python
run() {
  name="$1"; shift
  echo "=== $name :: $* ==="
  "$@" 2>&1 | tail -6
  echo "EXIT_CODE=${PIPESTATUS[0]}"
  echo
}
{
echo "### START $(date -u +%FT%TZ) HEAD=$(git rev-parse HEAD)"
run pli_baseline $PY -m pytest experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py
run gate2        $PY -m pytest tests/gate2 -q -p no:cacheprovider
run vip_fvs      $PY -m pytest tests/vip_fvs -q -p no:cacheprovider
run whole_repo   $PY -m pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py
for i in 1 2 3; do
  echo "=== digest run $i ==="
  $PY .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py 2>&1 | tail -4
  echo "EXIT_CODE=${PIPESTATUS[0]}"
done
echo "### END $(date -u +%FT%TZ)"
} > $LOG/regression.txt 2>&1
