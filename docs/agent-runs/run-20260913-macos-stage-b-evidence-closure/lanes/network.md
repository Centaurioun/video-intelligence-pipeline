# Network lane

run_id=run-20260913-macos-stage-b-evidence-closure
lane_id=network
model=gpt-5.6-luna
reasoning=medium
repository_root=/private/tmp/vip-stage-b-evidence-closure-lanes/network
worktree_path=/private/tmp/vip-stage-b-evidence-closure-lanes/network
branch=agent/run-20260913-macos-stage-b-evidence-closure/network
base_sha=d29c98d9715dcd0682a8fbbfcdbe10f487c70946
head_sha=d29c98d9715dcd0682a8fbbfcdbe10f487c70946
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/feasibility/macos_stage_b_network.py,src/gate0/feasibility/macos_stage_b_worker.py,tests/gate0/unit/test_macos_stage_b_network.py,tests/gate0/unit/test_macos_stage_b_worker.py,docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/lanes/network.md

## Scope

Wire the existing fixed five network probes into the Stage-B worker, preserving
the distinction between OS permission denial and ordinary network failure.

## Findings and implementation

`ProbeResult.to_dict()` now emits contract-ready `boundary` and `outcome`
fields. EPERM/EACCES (or the narrow sandbox diagnostic text) maps to
`APP_SANDBOX`/`DENIED`; refusal, timeout, DNS error, or route failure maps to
`NOT_OBSERVED` and is never upgraded to security evidence. Probe execution
fails closed before opening a socket when proxy/provider environment variables
are inherited. The worker performs the same child-side check, runs all five
fixed probes, persists them under `network.probes`, and marks the worker
`NEEDS_WORK` unless immutable identities and all five denial records pass.

## Verification

- `py_compile` passed for both production modules and both focused test files.
- `git diff --check` passed.
- A direct no-environment fake-socket oracle passed `network_pass()` for five
  EPERM/EACCES denials.
- Focused pytest could not run because the lane host Python has no pytest
  module (`No module named pytest`); no package installation or network access
  was attempted.

## Candidate state

Candidate files are the four assigned production/test paths. No unrelated
paths were changed. The candidate is ready for controller review/integration.
