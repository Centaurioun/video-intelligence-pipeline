# Verifier-binding lane memo

run_id=run-20260921-real-preview-autonomous-remediation-v1
lane_id=verifier-binding
task=Audit real preview verifier and PreviewArtifact binding to sealed RealPlanArtifacts/PreviewAuthorization; identify forged-success paths and minimal RED tests/fix design.
model=gpt-5.6-luna
reasoning=medium

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/remediation-verifier-binding
branch=agent/run-20260921-real-preview-autonomous-remediation-v1/verifier-binding
base_sha=e31db3e1a88d5e97ca77e3f48166ee9611d2182a
head_sha=e31db3e1a88d5e97ca77e3f48166ee9611d2182a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/verifier-binding.md

## Scope and evidence

Inspected `src/vip_fvs/real_preview_verifier.py`, `src/vip_fvs/local_preview.py` (`PreviewAuthorization`, `PreviewArtifact`, and adapter), `src/vip_fvs/real_plan.py`, and `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`. No protected source, real preview, provider, or cloud path was accessed.

## Findings

### F1 — HIGH: authority digest fields are not bound to the artifact

When `plan_artifacts` and `authorization` are supplied, `_authority_from_plan()` validates the supplied authority objects against each other, but `verify_preview()` never asserts:

* `artifact.plan_digest == plan_artifacts.plan_digest`;
* `artifact.placement_digest == plan_artifacts.placement_digest`;
* `artifact.mapping_digest == plan_artifacts.mapping_digest`; or
* `artifact.authorization_digest == authorization.record_digest`.

The optional `expected_*` parameters only compare caller-provided values to the artifact. If omitted (the natural sealed-authority call), an artifact forged with arbitrary self-consistent `p/l/m/a` values can pass all source/timing/output checks. Existing tests use matching fixture values and therefore do not detect this.

Minimal RED test: build the existing `_authority()` fixture with valid synthetic source/output/evidence/tool files, then `replace(artifact, plan_digest="f"*64)` (and independently each of placement/mapping/authorization digest) and call `verify_preview(..., plan_artifacts=plan, authorization=auth, ...)`; expect `PLAN_DIGEST_MISMATCH` (or a stable artifact-authority binding code). Repeat as a parameterized test for all four fields.

Minimal fix: immediately after `_authority_from_plan()` return, compare all four artifact fields to the returned authority values (`auth_values` should include plan/placement/mapping and authorization record digest, or compare directly to the typed objects), fail closed with the existing mismatch reason codes. Keep the optional `expected_*` checks for caller envelope consistency.

### F2 — HIGH: duck-typed authority objects bypass sealed-type guarantees

`_authority_from_plan()` uses `getattr()` and accepts any object exposing the expected attributes; it does not require `RealPlanArtifacts` and `PreviewAuthorization`. A caller can provide forged `SimpleNamespace` objects with self-consistent digest strings and a fake `compute_digest()`, causing the verifier to treat them as sealed authority. The adapter itself correctly uses `isinstance`, so verifier behavior is weaker than the producer seam.

Minimal RED test: pass a duck-typed `SimpleNamespace` plan/auth with otherwise valid fixture fields and assert `SOURCE_AUTHORITY_TYPE_INVALID` (or equivalent). Minimal fix: import and enforce `isinstance(plan_artifacts, RealPlanArtifacts)` and `isinstance(authorization, PreviewAuthorization)` before authority extraction; preserve `ARTIFACT_TYPE_INVALID` for the artifact itself.

### F3 — MEDIUM: authorization scope/lifecycle is not independently rechecked

The verifier checks artifact production/export flags but does not check the sealed authorization's `scope`, `revoked`, `expires_at`, or production/export flags. A genuine but revoked/expired authorization could still yield a PASS if an artifact is supplied. The local adapter checks lifecycle state, but the independent verifier should not rely on producer execution for acceptance. If this is within the remediation contract, add RED tests for revoked and expired authorization and reject with stable lifecycle codes; otherwise record as an explicit deferred boundary.

### F4 — MEDIUM: output path is not bound to authorization output_root

With sealed authority supplied, verifier hashes `artifact.output_path` but does not ensure it is under `authorization.output_root`. A forged artifact pointing at an unrelated local file can pass if its output digest is copied into the artifact. Add a RED test with output outside the authorized root and reject `OUTPUT_ROOT_MISMATCH` (or equivalent). This is an authorization binding issue adjacent to digest binding.

### F5 — MEDIUM: authorized tool configuration is not bound to artifact argv

Verifier checks executable byte digests against authorization when plan authority is supplied, but does not validate `authorization.tool_config_digest` against `tool_configuration_digest(artifact.ffprobe_tool, artifact.ffmpeg_tool)` or compare artifact argv to the closed authorized argv surface. A forged artifact can carry arbitrary argv while retaining valid tool file digests. Add a RED test and fail closed if the contract requires argv/configuration binding.

## Verification commands

Read-only inspection commands:

* `git status --short --branch`
* `git rev-parse HEAD`
* `sed` reads of the verifier, local preview, real plan, and adversarial verifier tests.

No canonical tests or source files were modified. No real media or protected source was accessed.

## Candidate changes

NONE (REVIEW_ONLY).

## Verdict

NEEDS_REMEDIATION: the sealed-authority verifier currently validates authority internals but fails to bind the four authority digests onto `PreviewArtifact`; this permits forged-success artifacts when optional expected digests are omitted. F1 is the minimal must-fix before accepting PASS; F2 should be fixed in the same patch to preserve typed sealed-authority guarantees.
