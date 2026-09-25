#!/bin/bash
cd /Users/yusuf/Repos/video-intelligence-pipeline || exit 99
LANE=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b
export PYTHONPATH=src:experiments
{
echo "=== whole_repo run 3 HEAD=$(git rev-parse HEAD) ==="
echo "test_indexer.py blob at start: $(git hash-object experiments/persistent_local_index/tests/test_indexer.py)"
.venv/bin/python -m pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py 2>&1 | tail -3
echo "EXIT_CODE=${PIPESTATUS[0]}"
echo "test_indexer.py blob at end: $(git hash-object experiments/persistent_local_index/tests/test_indexer.py)"
} > $LANE/logs/regression_third.txt 2>&1
