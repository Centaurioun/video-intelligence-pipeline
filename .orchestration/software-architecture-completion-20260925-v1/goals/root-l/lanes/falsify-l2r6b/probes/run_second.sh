#!/bin/bash
cd /Users/yusuf/Repos/video-intelligence-pipeline || exit 99
LANE=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b
export PYTHONPATH=src:experiments
{
echo "=== whole_repo run 2 $(git rev-parse HEAD) ==="
.venv/bin/python -m pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py 2>&1 | tail -3
echo "EXIT_CODE=${PIPESTATUS[0]}"
echo "=== PLI skip reasons ==="
.venv/bin/python -m pytest experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py -rs 2>&1 | grep -E "SKIPPED|passed" | sort | uniq -c
echo "=== vip_fvs xfail reasons ==="
.venv/bin/python -m pytest tests/vip_fvs -q -p no:cacheprovider -rx 2>&1 | grep -E "^XFAIL|xfailed" | sort | uniq -c
} > $LANE/logs/regression_second.txt 2>&1
