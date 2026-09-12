# CERT-B certification lane

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue13-cert-b
branch=agent/run-20260912-issue13-residual/cert-b
base_sha=808794d549c28cb08e8cd1b127dd45bf97ce1f9c
head_sha=808794d549c28cb08e8cd1b127dd45bf97ce1f9c
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue13-residual/lanes/cert-b.md

## Identity

- run/lane: run-20260912-issue13-residual/cert-b
- effective model/reasoning: gpt-5.6-luna / medium (assigned contract; runtime metadata not exposed in shell)
- task: fresh certification of determinism/TDD/launcher attestation evidence binding at exact certification base

## Evidence reviewed

- `src/gate0/launcher_attestation.py`, `scripts/gate0-run.sh`, `src/gate0/stages/preflight.py`, `src/gate0/cli.py`.
- launcher/config tests in `tests/gate0/integration/test_preflight_egress.py`, `tests/gate0/integration/test_cli_repeatability.py`, and `tests/gate0/unit/test_config.py`.
- exact Amendment 1 from approved planning commit `43b88062056a9f4df3d7b12103e7c37b34ac219c`; approved digests are reproduced by the implementation.

## Checks run

1. `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q` -> **165 passed**.
2. `PYTHONPATH=src .../python scripts/verify-gate0.py --config --digests --schemas --artifact-count=13 --repeatability --repeat-comparison-closure --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts --no-provider` -> **PASS** for every requested check.
3. `git diff --check` -> **PASS**.
4. Direct builder/validator probe -> approved argv digest `5034e67...0fa8e` and mount digest `63640c...bbd739`; final builder output validates and malformed flag/order mutations fail closed with `SANDBOX_ATTESTATION`.

## Findings

### Blocking: Amendment 1 structural-normalization requirement is not met

`normalize_actual_argv()` performs broad value-to-token substitution over every
argv position (`src/gate0/launcher_attestation.py:54-64`) and then separately
rewrites the value after `GATE0_SANDBOX_ATTESTATION_JSON`. Amendment 1 Section 3
requires positional/structural normalization that fails closed on unexpected
shape; it explicitly disallows broad global string substitution. The current
implementation can only be shown safe by the final tuple comparison for the
current template, but it does not itself enforce positional binding and has no
regression test proving that a run-specific value in a wrong semantic position
is rejected. Add a structural normalizer (or equivalent positional assertions)
and RED tests for misplaced logical values/attestation transport before
certification can pass.

### Non-blocking observations

- The two-pass launcher path does materialize, revalidate, and execute the same
  `final_argv` object (`main()` lines 136-143), and malformed shape mutations
  fail closed in direct probes.
- `validate_launch_policy()` recomputes final normalized argv/mount digests and
  compares them to config. However, it does not explicitly compare those
  returned final digests to the encoded attestation fields; this is currently
  invariant because the attestation is built from the approved expected
  digests, but an explicit assertion/test would better match Amendment 1 §7.
- No provider/cloud/network fallback surface was found in the requested static
  checks. Source media and package/lock files were not modified.
- Actual Linux `/usr/bin/bwrap` plus `/usr/bin/python3.11` execution is
  **NOT_OBSERVED** on this host (the launcher checks are fail-closed); this is
  permitted by the Goal and is not itself a blocker.

## Verdict

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK` for this certification
lane, due to the Amendment 1 structural-normalization blocker above. The
remaining deterministic, TDD/regression, no-egress, and same-final-argv checks
are green at the observed 165-test state.

candidate_head_sha=808794d549c28cb08e8cd1b127dd45bf97ce1f9c
