# CERT-B — Issue #14 launcher evidence review

## Preflight identity

- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-b`
- Branch state: detached HEAD (no branch)
- Base SHA: `e9a51b955900e8a2d0bc4bd9d28c95cadda8a45b`
- Head SHA before memo: `e9a51b955900e8a2d0bc4bd9d28c95cadda8a45b`
- Effective model/reasoning: `gpt-5.6-luna`, `medium`
- Write mode: `REVIEW_ONLY`; only this lane memo was created.

## Scope and evidence

Reviewed Amendment-1 primary closure requirements B1/B2/B3 in
`src/gate0/launcher_attestation.py` and
`tests/gate0/unit/test_launcher_attestation.py`.

- **B1 — PASS (MEASURED):** The durable mutation matrix has independent
  rejection tests for security-flag drift, mount-mode drift, mount-order drift,
  environment binding drift, interpreter invocation drift, CLI argument-shape
  drift, and both config-bound argv and mount-policy digest drift. Every case
  rejects with `SANDBOX_ATTESTATION`. `validate_launch_policy()` uses strict
  positional normalization and exact template/mount comparisons; it does not
  reconstruct or globally substitute a mutated argv.
- **B2 — PASS (MEASURED):**
  `test_launch_execs_exact_last_validated_final_argv` injects the exec seam,
  records every policy validation, and asserts the injected `execv` receives
  exactly the last validated final argv (including executable at `argv[0]`).
  Production `launch()` passes the returned final tuple directly to `execv`
  after `prepare_validated_launch()`.
- **B3 — PASS (MEASURED):**
  `test_prepare_validated_launch_binds_final_observed_digests_to_transported_attestation`
  explicitly compares final observed argv and mount digests with both the
  transported attestation fields and canonical config fields. A companion
  mutation test changes the attestation argv digest and confirms fail-closed
  rejection. The final path performs a second validation after attestation
  transport and checks both equality chains before the exec seam.
- Main path does not reconstruct a different argv at the exec boundary: the
  exact `final_argv` returned by preparation is passed to `execv`.
- Host execution: **NOT_OBSERVED**. `/usr/bin/bwrap` and/or
  `/usr/bin/python3.11` are unavailable on this host, so no real process-boundary
  launcher execution was claimed or attempted.

## Commands and results

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_launcher_attestation.py -q`
  — **PASS**, 11 passed.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_config.py -q`
  — **PASS**, 9 passed.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q`
  — **PASS**, 179 passed.
- `git diff --check` — **PASS**.

## Verdict

**CERT-B PASS / no blockers.** Amendment-1 B1/B2/B3 durable evidence is present
and green at the assigned base. The only unavailable evidence is actual host
launcher execution, correctly retained as `NOT_OBSERVED`.
