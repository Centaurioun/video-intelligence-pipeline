# Lane L-authorization-tests

## Preflight

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/L-authorization-tests
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/L-authorization-tests
branch=agent/run-20260921-local-semantic-pilot-implementation/L-authorization-tests
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=CANDIDATE_WRITE
allowed_write_paths=tests/vip_fvs/unit/test_pilot_authorization.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/L-authorization-tests.md

## Identity

- Run: `run-20260921-local-semantic-pilot-implementation`
- Lane: `L-authorization-tests`
- Effective model/reasoning: `gpt-5.6-luna/medium` (VERIFIED EFFECTIVE by spawn contract)
- Task: write RED-first fail-before-processing tests for missing/mismatched exact authorization fields and assert no model/decode/index calls.

## Status

Preflight recorded; RED tests added.

## Scope and evidence

The approved packet fixes the authorization interface as `PilotAuthorization`,
`load_pilot_authorization(path)`, and `require_pilot_authorization(...)`. Tests
cover the exact source, digest, purpose, model, runtime, index/output, and
allowed-stage fields; they also cover directory input and the missing-envelope
coordinator path. Processing spies assert that model-runtime construction,
decode, and index calls remain untouched when validation fails.

## Checks

- `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_pilot_authorization.py -q`
  - RED as expected at the frozen base: collection fails because the planned
    `vip_fvs.local_semantic` module is not yet present.
- `git diff --check`: pending before commit.

## Candidate files

- `tests/vip_fvs/unit/test_pilot_authorization.py`
- this lane memo

## Blockers

No lane blocker; the expected RED is the dependency edge to the authorization
and local-semantic implementation lanes.
