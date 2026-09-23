# Lane verifier-fix

## Identity

- Run: `run-20260921-real-preview-autonomous-remediation-v1`
- Lane: `verifier-fix`
- Branch: `agent/run-20260921-real-preview-autonomous-remediation-v1/verifier-fix`
- Base SHA: `abac1e86353c590d69fb592dd8d8a9760bb36b5e`
- Executor: Codex, `gpt-5.6-luna`, reasoning `medium`
- Write scope: `src/vip_fvs/real_preview_verifier.py`, `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`, and this lane memo

## Finding and fix

`verify_preview` already re-derived the plan, placement, mapping, and authorization digests when `plan_artifacts` and `authorization` were supplied, but it did not compare those sealed values to the same four digest fields returned in the untrusted `PreviewArtifact`. Consequently, a forged artifact could retain valid source/output bytes and pass the authority/evidence path while omitting or replacing one of those bindings.

The verifier now carries all four re-derived authority digests through `_authority_from_plan` and fails closed with the existing stable reason code for any `PreviewArtifact` mismatch:

- `PLAN_DIGEST_MISMATCH`
- `PLACEMENT_DIGEST_MISMATCH`
- `MAPPING_DIGEST_MISMATCH`
- `AUTHORIZATION_DIGEST_MISMATCH`

The comparison occurs immediately after sealed authority validation and before source/evidence or tool work.

## Tests

Added a parametrized adversarial regression that forges each digest independently while supplying otherwise valid sealed plan/authorization/evidence inputs. Each case must be refused with its corresponding reason code.

Checks run:

- `python3 -m compileall -q src/vip_fvs/real_preview_verifier.py tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py` — PASS
- `git diff --check` — PASS
- `PYTHONPATH=src uv run --with pytest pytest -q tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py` — BLOCKED during collection because the checkout's package import requires undeclared local dependency `persistent_local_index` (after the first missing dependency, `numpy` was supplied ephemerally; no repository files or lockfiles were changed).

The test was written before the implementation change. Full pytest execution remains environment-blocked as above; no real source or preview media was used.

## Changed paths

- `src/vip_fvs/real_preview_verifier.py`
- `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/verifier-fix.md`

## Verdict

`PASS_WITH_ENVIRONMENT_BLOCKER`: implementation and regression test are complete; static checks pass. Parent should run the focused suite in an environment containing the repository's local runtime dependencies before canonical acceptance.
