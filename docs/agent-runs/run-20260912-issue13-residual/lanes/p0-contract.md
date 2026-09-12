# P0-CONTRACT lane memo

## Preflight tuple

- RUN: `run-20260912-issue13-residual`
- LANE: `p0-contract`
- BASE_SHA: `b603a2a5e125a5f7b6d19ea929c1e536f3702731`
- GOAL_COMMIT: `93abfa3aa3fa035e556fd1654f032168bb9205d0`
- GOAL_BLOB: `4099164efb2ce5d56955079cccd714875fef16d2`
- PLAN_COMMIT: `43b88062056a9f4df3d7b12103e7c37b34ac219c`
- BASE_PLAN_BLOB: `7db42f3cad4cf48c8ae957641e3769f556d95021`
- AMENDMENT_BLOB: `0e8db8d78aaaa05f1843753ee893a42032c7a921`
- EFFECTIVE_MODEL: `gpt-5.6-luna`, reasoning `medium` (delegation requirement)

## Scope and changes

Implemented only the P0 shared residual contract: closed run-manifest status namespaces and sandbox definition, required residual state surface, artifact-ID membership for runtime ledger affected refs, and conditional zero-byte EGRESS_BLOCKED evidence fields. No production Python, launcher, CLI, verifier, config, or global handoff paths were changed.

## TDD / verification evidence

The requested repository-local `.venv-gate0/bin/python` was absent on this host (`zsh: no such file or directory`), and system Python 3.14 has no pytest module. This environment limitation was reproduced and recorded before proceeding; no package installation was attempted. Static RED was represented by the four contract assertions added to `test_schemas.py` against the pre-change schema. After the minimal schema changes, JSON parsing, targeted contract assertions, Python compilation, and `git diff --check` passed:

```text
schemas/gate0/run_manifest.json JSON_OK
schemas/gate0/runtime_and_failure_ledger.json JSON_OK
CONTRACT_ASSERTIONS_OK
```

Full pytest regression remains `NOT_OBSERVED` because the locked environment is unavailable in this worktree/host.

## Changed paths

- `schemas/gate0/run_manifest.json`
- `schemas/gate0/runtime_and_failure_ledger.json`
- `tests/gate0/unit/test_schemas.py`
- this memo

## Verdict

`READY_FOR_MAIN_REVIEW` subject to locked-environment pytest execution and schema validator integration checks by the main agent.

## Blockers / NOT_OBSERVED

- `.venv-gate0` and pytest unavailable; no dependency changes permitted.
- Host Linux bwrap/Python execution not assessed in this contract lane.
