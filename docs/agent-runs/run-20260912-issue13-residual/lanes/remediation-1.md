repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue13-remediate
branch=agent/run-20260912-issue13-residual/remediate
base_sha=62b0d88
head_sha=62b0d88
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/launcher_attestation.py,src/gate0/contracts/validator.py,tests/gate0/unit/test_config.py,tests/gate0/integration/test_preflight_egress.py,tests/gate0/integration/test_verifier_semantic_closure.py,docs/agent-runs/run-20260912-issue13-residual/lanes/remediation-1.md

## Remediation

The launcher normalizer previously performed global value substitution, allowing a
run-specific logical value to be accepted when misplaced in a flag or literal
argument. It now validates exact length and each positional slot, replacing only
the declared dynamic slots (including the attestation payload and REPO_ROOT/src).
Unexpected shape fails closed with `SANDBOX_ATTESTATION`. `build_bwrap_argv` now
materializes the source path consistently with that contract.

Semantic closure now requires the complete 13-field sandbox attestation surface,
strict boolean safety flags, and a sentinel attempt whose serialized stage is
exactly `preflight`, rather than checking only the child-network sentinel flag.

Added regression tests for misplaced launcher values, incomplete attestation, and
sentinel attempts with a non-preflight stage.

Checks:

* `git diff --check` PASS
* `PYTHONPATH=src uv run --with pytest pytest -q tests/gate0/unit/test_config.py tests/gate0/integration/test_verifier_semantic_closure.py` — 16 passed
* `PYTHONPATH=src uv run --with pytest pytest -q tests/gate0/integration/test_preflight_egress.py` — 12 passed
* `PYTHONPATH=src python3 -m py_compile ...` PASS

No package files, configuration, global handoff, source media, or external
resources were changed. Linux bwrap/Python execution remains NOT_OBSERVED on this
host; fail-closed behavior is retained.
