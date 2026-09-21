# Task 1 review remediation — measured real-source probe

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=task1-review-fix
task=Remediate blocking Task 1 review findings for the local measured ffprobe boundary
model=gpt-5.6-luna
reasoning=medium
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task1-review-fix/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task1-review-fix
base_sha=15be130ed701fd1631b15690cead8d60d443e775
allowed_write_paths=src/vip_fvs/real_source_probe.py,src/vip_fvs/source_adapter.py,tests/vip_fvs/unit/test_real_source_probe.py,tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task1-review-fix.md

## Preflight

- Confirmed worktree and branch above; `HEAD` matched the assigned base SHA.
- Reviewed `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/review-task1.md` before editing.
- Scope remained synthetic/local only. No real media, provider, model, archive, or network execution.
- Existing product changes were limited to the assigned probe boundary; no third-party source was touched.

## Review findings verified and remediated

1. **Implicit executable discovery (blocking):** removed the `ffprobe` default and made `executable` required. Bare names are rejected with `EXPLICIT_EXECUTABLE_REQUIRED`; argv records the caller-provided path.
2. **Incomplete source/policy identity (blocking):** made `source_revision_id` and `policy_identity` required keyword arguments and reject empty/whitespace values with stable refusal reasons.
3. **Source hash ordering (blocking):** re-read and re-hashed the source after both raw and canonical probe artifacts are published; any mutation fails closed with `SOURCE_DIGEST_MISMATCH`.

## Tests and verification

TDD regressions were added for required executable/identity inputs and mutation during artifact publication. Existing probe boundary tests were updated to provide explicit identities and executable paths.

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q` — **PASS (16 passed)**
- `python3 -m py_compile src/vip_fvs/real_source_probe.py src/vip_fvs/source_adapter.py tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py` — **PASS**
- `git diff --check` — **PASS**

status=HANDOFF_READY
verdict=FIXED_BLOCKING_FINDINGS
blockers=none
