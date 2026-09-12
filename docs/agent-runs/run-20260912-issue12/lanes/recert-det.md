# Issue #12 recertification — determinism/test

- **Lane:** `recert-det`
- **Branch:** `agent/run-20260912-issue12/recert-det`
- **Base SHA:** `c5fbb68e257d9ee15312d7bc57d2e104e81da6e1`
- **Scope:** whole-branch determinism and test certification after the single
  authorized whole-branch remediation.
- **Effective model:** `gpt-5.6-luna`, reasoning `medium`.

## Observed checks

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — **143 passed**.
- Focused temporal/ranking/repeatability/verifier run — **35 passed**.
- `scripts/verify-gate0.py --synthetic-only --deny-network --schemas
  --foreign-keys --artifact-count=13 --secrets --redaction
  --prohibited-artifacts --no-provider --repeatability
  --repeat-comparison-closure` — all requested checks **PASS**, including
  `repeatability=PASS`, `repeat_comparison_closure=PASS`,
  `artifact_count=13`, and `schemas=PASS`.
- T02–T11 lane memos retain observed RED → GREEN → regression evidence. The
  temporal media suite exercises rational PTS, VFR/non-unit time bases,
  duplicate/equal PTS, missing PTS/tie evidence, boundary handling, target
  conservation, and presentation-order selection. Ranking tests cover exact
  cosine, bytewise total ordering, rational tie keys, failed-vector status
  retention, non-finite/zero/non-normalized vectors, collisions, and no-gold
  input. Repeat tests cover fresh-process replay, mode binding, identity
  tampering, malformed/partial comparison records, and changed digest denial.

## Verdict

**NEEDS_WORK**.

One whole-branch blocker remains materially relevant to the test/evidence
contract: `scripts/gate0-run.sh` checks for `/usr/bin/bwrap` and
`/usr/bin/python3.11` and launches the isolated process, but it does not
compute or publish the launcher `argv_digest`/`mount_policy_digest`, pass a
launcher attestation into the child, or bind that observed process-boundary
evidence to `run_manifest.json`. The implementation only tests this boundary
through literal launcher-token assertions and injectable synthetic preflight
objects. The host also lacks the required runtime binaries, so actual process
boundary execution remains `NOT_OBSERVED`; this must not be represented as a
runtime PASS. This is the same bounded T04 process-attestation gap identified
by the prior whole-branch certification and was not changed by the permitted
remediation.

The deterministic temporal/ranking/repeatability behavior and available
synthetic verifier evidence otherwise pass at this SHA. No implementation
files were changed by this lane.

