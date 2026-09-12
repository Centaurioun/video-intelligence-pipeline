# I1-CLI lane memo

- Run/lane: `run-20260912-issue13-residual` / `i1-cli`
- Base SHA: `3a66ae7`
- Effective model/reasoning: `gpt-5.6-luna` / `medium`
- Exclusive writes: `src/gate0/cli.py`, `tests/gate0/integration/test_cli_repeatability.py`, this memo.
- Scope: R1/R2 convergence only; no schema, launcher, lifecycle, verifier, config, or global handoff changes.

## TDD and verification

The RED target was the absent CLI predecessor gate and absent preflight attestation/sentinel publication path. The minimal GREEN implementation adds durable `stage_order_decision` gating, run/output identity checks, closed attestation ingress, four typed `EGRESS_BLOCKED` rows, and same-directory two-artifact atomic publication with restoration of the manifest on second replacement failure. Existing repeat handling is unchanged.

Commands:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py -q
12 passed
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
160 passed
git diff --check
```

Host note: the worktree has no local `.venv-gate0`; verification reused the repository-local locked environment at `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0`. No package installation, provider request, model download, archive/media execution, or runtime sandbox execution occurred.

## Handoff

Candidate commit and changed-path list are recorded by Git. Verdict: `READY_FOR_REVIEW`. Blockers: actual bwrap/Python process-boundary execution remains `NOT_OBSERVED` on this host; synthetic binding and fail-closed behavior are covered.
