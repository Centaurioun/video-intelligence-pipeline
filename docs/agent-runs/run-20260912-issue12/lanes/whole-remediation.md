# Whole-branch remediation lane

- run_id: run-20260912-issue12
- lane_id: whole-remediation
- base_sha: d84c5c578a760bc875c18c9dbb86ecb867a564fc
- model: gpt-5.6-luna
- reasoning_effort: medium
- write_mode: exclusive remediation surfaces assigned by main agent
- scope: union of whole-branch certification findings only; no T02/T03/T05-T09 core changes
- boundary: synthetic/local-only, no network, provider, model, archive, or dependency changes
- status: HANDOFF_READY

## Changes

- Added strict legal CLI stage surface with explicit `NOT_OBSERVED` handlers and exact option rejection.
- Added fail-closed T08 validation for typed mapping/origin/time-base and non-negative uncertainty evidence.
- Added report metrics digest projection and manifest owner/digest binding.
- Added fail-closed T10 comparison-record closure (partial/malformed maps exit 20).
- Updated receipt with observed remediation evidence.

## Verification

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — 143 passed.
- `... scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13 --synthetic-only --repeatability --repeat-comparison-closure --deny-network --no-provider --secrets --redaction --prohibited-artifacts` — all requested checks passed.
- `git diff --check` — passed.
