#!/usr/bin/env bash
# Re-runnable driver for lane-falsify-l2-concurrency (Root-L adversarial lane).
#
#   bash run_all.sh            # runs every probe twice, logs under /tmp
#
# READ-ONLY w.r.t. the repository: all state lives in /tmp/falsify-l2-concurrency.
set -u
REPO=/Users/yusuf/Repos/video-intelligence-pipeline
LANE=$REPO/.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2-concurrency
OUT=/tmp/falsify-l2-concurrency
cd "$REPO" || exit 1
mkdir -p "$OUT"
echo "base_sha=$(git rev-parse HEAD)"
for round in 1 2; do
  for probe in p1_samegen p2_race p3_space p4_nodeadlock p5_loser p6_late p7_norm p8_relabs; do
    echo "=== round $round $probe"
    PYTHONPATH=src:experiments timeout 1800 .venv/bin/python "$LANE/$probe.py" \
      > "$OUT/${probe}.round${round}.log" 2>&1
    echo "    rc=$? tail=$(tail -1 "$OUT/${probe}.round${round}.log" | head -c 160)"
  done
done
echo "=== git status (must be empty) ==="
git status --porcelain -uno
