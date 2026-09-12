# T08 evaluation lane

run_id=run-20260912-issue12
lane_id=t08-evaluation
model=gpt-5.6-luna
reasoning_effort=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/issue12-t08
branch=agent/run-20260912-issue12/t08
base_sha=5a699baaeebcce3a4f54e3cc4c80a6daa5f0298c
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/evaluation.py,src/gate0/stages/evaluate.py,src/gate0/stages/report.py,tests/gate0/unit/test_metrics_decision.py,tests/gate0/fixtures/golden/judgments.json,tests/gate0/fixtures/golden/metrics.json,docs/agent-runs/run-20260912-issue12/lanes/t08-evaluation.md

## Scope

Implemented local-only T08 reviewer-input validation, blinded two-arm/two-reviewer judgment projection, fixed 24-positive metric denominators, six-family metrics, absent-query diagnostics, paired lift, and decision precedence. No provider, network, model, archive, or source-media access.

## TDD evidence

- RED: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_metrics_decision.py -q` failed at collection because `gate0.evaluation` did not exist.
- GREEN: same command passed (`3 passed`).
- Regression/refactor: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` passed (`70 passed`). `git diff --check` passed.
- Verifier: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --metrics --decision-precedence --judgment-owner=T08 --review-input=tests/gate0/fixtures/golden/judgments.json` is `NOT_OBSERVED`; current verifier exposes only T01 flags and exits usage 2 for T08 options.

## Implementation

`evaluation.py` validates authorized-root reviewer files, closed fields, exact two blind tokens, unknown-token rejection, duplicate reviewer keys, typed assertion projections, two distinct reviewers, adjudication on disagreement, and maps tokens to arm IDs only after validation. `evaluate` emits the specified primary, paired, family, and absent metric IDs with fixed denominators. `stages/report.py` owns precedence and exposes a closed report projection plus Markdown renderer. Fixtures are synthetic test-only inputs.

## Handoff

Candidate commit: `0589374f4313b91da1396646ded2a3569a7e5e75`.

Status: DONE_WITH_CONCERNS — verifier limitation above is inherited from the current base and is not changed in this lane.
