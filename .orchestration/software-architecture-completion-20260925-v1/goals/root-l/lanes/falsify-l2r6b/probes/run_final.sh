#!/bin/bash
cd /Users/yusuf/Repos/video-intelligence-pipeline || exit 99
LANE=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b
export PYTHONPATH=src:experiments
PY=.venv/bin/python
{
echo "### FINAL STABLE MEASUREMENT $(date -u +%FT%TZ) HEAD=$(git rev-parse HEAD)"
echo "test_indexer blob: $(git hash-object experiments/persistent_local_index/tests/test_indexer.py)"
for i in 1 2; do
  echo "=== PLI run $i ==="; $PY -m pytest experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py 2>&1 | tail -2; echo "EXIT_CODE=${PIPESTATUS[0]}"
done
echo "=== gate2 ==="; $PY -m pytest tests/gate2 -q -p no:cacheprovider 2>&1 | tail -2; echo "EXIT_CODE=${PIPESTATUS[0]}"
echo "=== vip_fvs ==="; $PY -m pytest tests/vip_fvs -q -p no:cacheprovider 2>&1 | tail -2; echo "EXIT_CODE=${PIPESTATUS[0]}"
echo "=== whole_repo ==="; $PY -m pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py 2>&1 | tail -2; echo "EXIT_CODE=${PIPESTATUS[0]}"
for i in 1 2 3; do echo "=== digest run $i ==="; $PY .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py 2>&1 | tail -2; echo "EXIT_CODE=${PIPESTATUS[0]}"; done
echo "### END $(date -u +%FT%TZ) HEAD=$(git rev-parse HEAD)"
} > $LANE/logs/regression_final.txt 2>&1
