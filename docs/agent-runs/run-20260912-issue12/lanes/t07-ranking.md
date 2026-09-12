# T07 ranking lane

run_id=run-20260912-issue12
lane_id=t07-ranking
model=gpt-5.6-luna
reasoning_effort=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/issue12-t07
branch=agent/run-20260912-issue12/t07
base_sha=f5f0701e26f78e653f5a43817de016f0378cea8f
head_sha=06583a2ebbf998cd5bb3e528dba53663f620817c
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/ranking.py,src/gate0/stages/rank.py,tests/gate0/unit/test_ranking.py,tests/gate0/fixtures/golden/ranking.json,docs/agent-runs/run-20260912-issue12/lanes/t07-ranking.md

## Scope

Implement T07 deterministic local ranking only. No labels, judgments, provider,
network, model, or archive access. TDD evidence and final handoff are appended
before commit.

## Evidence

- RED: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_ranking.py -q` failed at collection because `gate0.ranking` did not exist.
- GREEN: same command passed, `9 passed`.
- Regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` passed, `67 passed`.
- Repeatability: two fresh pytest invocations produced byte-identical output; `git diff --check` passed.
- `scripts/verify-gate0.py --ranking --determinism` is NOT_OBSERVED on this base because the verifier exposes only T01 flags and exits with usage error for those options.

## Implementation

Added explicit in-memory vector join, float64 finite local cosine, normalized
vector validation, failed status retention, bytewise UTF-8 total ordering,
reduced rational window-start key handling, collision rejection, and a thin
stage adapter. No network/provider/model/archive calls are present.

Candidate commit: `7746cee1fc247ceeaa1b0f0e839495afc1dc85df`.

## Fix round 1 report

- RED: six new tests failed as expected: one missing-window-start case and
  five missing-descriptor cases; the new subprocess test exposed no issue.
- GREEN: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_ranking.py -q` passed (`16 passed`).
- Regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` passed (`74 passed`).
- Changes: rank-eligible rows now require explicit reduced-rational window
  starts and vector digest/encoding/normalization/pooling/accumulation
  descriptors; added fresh-process deterministic output coverage.

Fix commit: `06583a2ebbf998cd5bb3e528dba53663f620817c`.
