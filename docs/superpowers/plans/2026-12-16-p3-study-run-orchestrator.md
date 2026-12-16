# P3 Study Run Orchestrator Implementation Plan

**Directive:** VIP-RUL-141
**Base:** `9be8dfe6eb1f2346290d889a79c28e45b3fb9d45`
**Product write scope:** `src/vip_fvs/retrieval_study_run.py`, `tests/vip_fvs/unit/test_retrieval_study_run.py`

## Goal

Add a deterministic, pure coordinator that composes the existing retrieval study adapter for a frozen query-by-arm study. It records every planned pair, distinguishes completed results, completed-empty, explicit abstention, failed, not-run, and missing work, produces disjoint blinded/public and private artifacts, and recomputes frozen-label metrics without invoking retrieval, models, media, providers, or filesystem/network operations.

## Design boundaries

- Preserve the existing adapter's ranking, candidate conversion, clustering, blinding resolver, and metric semantics.
- Keep the primary `semantic` versus `metadata` (`MATCHES_ONLY`) comparison independent of the `metadata_forced_top_k_sensitivity` arm. Compute K=5 and K=10 separately.
- Report frozen-universe counts and actually completed paired counts distinctly; rely on adapter denominators and expose coverage rather than silently filtering to complete cases.
- Use private run-seed-derived deterministic ordering for public judge rows. Public records contain only adapter allowlisted fields and disclose no arm, rank, score, source identity, locator, or PTS/timebase. Keep labels out of the initial export.
- Per the accepted RUL-140 contract, public rows intentionally include `query_id` and query text so judges can assess relevance. The blinding claim is limited to arm, rank, score, source identity, and temporal locator; query disclosure must not be described as query-blind.
- Require a caller-supplied unique 32-byte CSPRNG secret; derive distinct domain-separated HMAC keys for judge IDs and public ordering. Never return or persist the root secret in result artifacts or Git.
- Recursively copy/freeze result containers and expose a SHA-256 digest over canonical JSON normalization of provenance, ledger, coverage, judgment/resolver/ranking records, and all metric outputs. This is an in-memory identity binding; persistence and external tamper protection remain outside this pure coordinator.
- Preserve query, arm, source snapshot, retrieval configuration, model/tool identity, and source-native temporal provenance exactly as immutable values.
- No callback or pluggable executor is accepted; all inputs are already-produced records.

## TDD implementation sequence

1. Add coordinator tests for immutable/frozen spec validation, exact pair-universe validation, duplicate/unknown pairs, and deterministic row ordering. Run the focused tests to record RED.
2. Implement frozen study/arm/pair data types and stable validation in the new module; rerun focused tests.
3. Add tests for all execution states, result/status consistency, missing pair materialization, and exact provenance/timebase preservation. Implement ledger assembly and adapter input mapping.
4. Add tests for blinded public/private separation, initial label-free export, stable seeded pseudorandom public order, and sensitivity-arm noninterference. Implement artifact assembly and deterministic ordering.
5. Add tests for frozen-label recomputation, independent K=5/K=10 calls, explicit no-match/abstention distinction, incomplete-pair coverage, and the accepted numerical oracle. Implement metrics composition and immutable output.
6. Run focused coordinator tests, adapter tests, and the four RUL-136 regression suites using the authorized isolated task environment. Run workspace verifier and scoped secret audit; inspect exact diff and candidate identities.

## Adversarial cases

- Duplicate, missing, and unknown query-arm keys; duplicate candidate IDs; candidates outside the declared pair; invalid ranks, statuses, and source/configuration identities.
- Failed, not-run, or missing pairs with candidates; completed-empty confused with abstention; partial pairs counted as paired success.
- Forced-top-k sensitivity rows altering primary arms, paired denominator, or K=5/K=10 results.
- Public artifacts exposing private fields through keys or order; public ordering revealing arm/rank/source; labels present before adjudication.
- Metric recomputation mutating frozen inputs or producing unstable serialized values.
- Temporal evidence altered, converted, or detached from exact occurrence/revision/stream/timebase and half-open PTS interval.

## Verification and handoff

Record exact commands, interpreter identity, test exit codes/counts, workspace-verifier exceptions, secret-scan result, independent review dispositions, signed commit/tree, remote readback, and unchanged main observation. Publish only to the authorized candidate branch with a fast-forward-safe non-force push. Engineering integration, D3 implementation/execution, RUL-130B, product acceptance, Gate promotion, and canonical-main mutation remain held.

### Current candidate evidence

- Secret-seed contract TDD RED: at pre-hardening commit `be9e6d5e4aa8f050299d0342d5f216bea7821cdd`, the new test `test_secret_seed_is_fixed_length_bytes_and_never_returned` failed because a guessable string seed did not raise `INVALID_RUN_SEED` (exit 1; `1 failed, 9 deselected`). The test file alone was copied into a separate detached worktree; the candidate worktree was not modified by this check.
- Artifact-integrity TDD RED/GREEN: before digest/freeze support, `test_result_artifact_digest_binds_content_and_nested_values_are_frozen` failed with `AttributeError` because `StudyRunResult` had no `artifact_digest` (exit 1; `1 failed, 10 deselected`). After implementation, that focused test passed (exit 0; `1 passed, 10 deselected`); it checks digest shape, determinism, content sensitivity, and recursively immutable result values.
- GREEN/regression command: `PYTHONPATH=src:experiments:scripts /Users/yusuf/.codex/task-envs/vip-rul136-pytest/bin/python -m pytest -q tests/vip_fvs/unit/test_retrieval_study_run.py tests/vip_fvs/unit/test_retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_pilot_retrieval.py tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py tests/vip_fvs/unit/test_temporal_handles.py` (exit 0; `90 passed`). Interpreter: existing task environment, Python 3.14.9.
- Final cumulative candidate rerun after digest/freeze remediation: the same exact six-suite command exited 0 with `91 passed`.
- Workspace command: `bash scripts/verify-workspace.sh --feature-worktree` (exit 0; one reference-pack source/map integrity check `SKIPPED / NOT_OBSERVED` because external sources are unavailable in the isolated worktree; tracked-file secret scan clean; development source authorization `DISABLED_BY_OWNER`).
- Public-judgment review confirmed the frozen RUL-140 contract intentionally exposes `query_id` and query text while withholding arm/rank/score/source/locator details. Tests assert these fields are present and strengthen seed checks by validating raw/hex secret absence and distinct seed-derived judge IDs.
- The first independent metric review questioned the no-match judged-useful denominator; follow-up reconciled it against the RUL-140 exact oracle (`0/5` fixed K slots, distinct from any-result `0/1` or `1/1`) and found no remaining metric/status-mapping defect.
- The cumulative provenance review found no loss of source-native occurrence/revision/stream/timebase/half-open PTS data, confirmed recursive freezing and canonical digest coverage, and stated its limits (caller-supplied provenance is not externally authenticated; persisted-artifact tampering is outside scope). Cumulative scope/code-quality review returned `READY`; the D3 report trailing whitespace was removed.
- The D3 design review identified overbroad egress wording and a citation absent from this candidate. The report now explicitly treats candidate egress denial as unproven and cites the available RUL-129 historical RUL-122 summary while disclosing that the underlying packet is not revalidated here. Follow-up review returned `READY`; D3 remains held.
- The final code candidate is signed commit `85ad4f8d8b213731b7cdc23e2b38483be04bfe76`, tree `50e27b157319947bafc0381a3b17126d0cf4ad60`; it was pushed non-force and direct `git ls-remote` readback matched. Canonical local/origin/remote main remained `8b726fdb38835b808deddf6a654b22575abb3889`. All signed candidate commits verify `Good`.
- Final cumulative independent reviews: statistics/status mapping `READY`; provenance/immutability/artifact binding `READY`; privacy/blinding `READY`; code-scope/purity/diff hygiene `READY`; D3 report `READY`. Reviews were static and did not run tests or qualify runtime behavior.
- The frozen RUL-140 numeric oracle defines `confirmed_no_match_judged_useful_rate` on fixed K=5 slots per no-match query (0/5 here), separately from observed candidate count and `confirmed_no_match_any_result_rate` (0/1 or 1/1). This is not a candidate-count denominator.
- This evidence establishes synthetic unit/regression behavior and workspace structure only. It does not establish runtime, media, model, native application, or Gate readiness.
