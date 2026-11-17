# AC06 Legacy SigLIP2 Generation Trust Implementation Plan

> **Execution note:** This is a design-only plan. Before implementation, obtain a separate exact-scope Owner authorization and follow the repository orchestration policy then in force. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prevent ambiguous fake SigLIP2 vectors from passing authentic generation selection while retaining historical evidence and verified authentic compatibility.

**Architecture:** Keep semantic-space identity unchanged. New authentic SigLIP2 generations use schema v2 and a generation-bound provenance receipt; an actual `AuthenticSiglip2Session` is required to create them. An independently reviewed attestation digest supplied by the Owner gates resume/append/query, and the verifier binds stable manifest, committed SQLite, and vector bytes.

**Tech Stack:** Existing Python CLI, dataclasses, `hashlib`, SQLite/WAL, file locks, NumPy, pytest. No new dependencies, signing framework, database, service, model inference, or protected media.

**Spec:** [2026-11-17 AC06 legacy generation trust design](../specs/2026-11-17-ac06-legacy-generation-trust-design.md)

## Execution authorization gate

This plan was authorized under `ODR-20261117-VIP-AC06-LEGACY-TRUST-DESIGN-01`. **It is not implementation authority.** Before any code or test edits, obtain a separate exact-path implementation grant, branch/base and expiry. No implementation, commit, push, PR update, merge, real index inspection, model operation, protected media, or Gate promotion is authorized by this plan.

## Global Constraints

- Ambiguous legacy SigLIP2 generations are refused unless independently verified provenance binds exact current artifact bytes.
- Preserve all historical generation files, receipts and SigLIP1 behavior.
- Do not alter embedding semantics, model/processor metadata, or semantic-space IDs to carry provenance.
- Never accept a self-declared authenticity marker or producer-generated signature alone.
- Validate at create/resume/write and selection/open/query; query trust checks precede authentic text-model construction.
- Bind finalized manifest, checkpointed committed SQLite state and committed vector payload without circular hashes.
- Refuse WAL ambiguity, partial/uncommitted state, mismatched digests and unverified legacy state without mutation.
- Tests use generated fixtures and temporary indexes only; no model load/inference, protected media, package install, network, Gate promotion or A03+ work.
- Owner-supplied reviewer-attestation digest provides operational assurance only. Do not claim cryptographic attestation or protection against malicious local-host/source/verifier control.

## Review Focus

- Fake old v1 SigLIP2 shares semantic/generation identity with authentic v1: pin refusal before embedder construction in `test_cli_e2e.py`.
- A receipt copied from another generation or matching only sizes can falsely appear relevant: pin exact generation and digest mismatch refusals in provenance tests.
- SQLite WAL or uncommitted vector tail makes hashes unstable/incomplete: pin checkpoint, committed-prefix and refusal behavior in storage/indexer tests.
- New schema must not change SigLIP1 or synthetic SigLIP2 semantics: pin model-space and CLI identity regressions.
- Interruption can leave files that look openable but lack trusted completion: pin no-resume/no-query and preservation of bytes in storage/search tests.

---

## File and ownership map

One authorized implementation writer owns the following exclusive source/test set for the whole execution. Do not split writing ownership across simultaneous workers.

- Create `experiments/persistent_local_index/generation_provenance.py`: generation receipt format, stable artifact hashing, external expected-digest validation.
- Modify `experiments/persistent_local_index/siglip2_native.py`: expose a provenance context only from the checked native authentic loader/session; fake/injected sessions cannot construct the production context.
- Modify `experiments/persistent_local_index/model_space.py`: v2 provenance contract/version in generation spec and manifest, deterministic v2 ID derivation, backward reading of v1 without treating it as trusted.
- Modify `experiments/persistent_local_index/storage.py`: v2 state validation, write/resume gates, stable WAL/checkpoint finalization, exclusive/shared lock use.
- Modify `experiments/persistent_local_index/indexer.py`: require verified session context for v2 writes; finalize and emit provisional artifact-bound receipt after all source transactions.
- Modify `experiments/persistent_local_index/search.py`: verify v2/approved receipt and current artifact bytes before opening a generation for query.
- Modify `experiments/persistent_local_index/cli.py`: expose the required expected reviewer-attestation digest for authentic SigLIP2 query and resume/append; perform checks before embedder construction or mutation.
- Tests: `test_siglip2_session.py`, `test_model_space.py`, `test_storage.py`, `test_indexer.py`, `test_search.py`, and `test_cli_e2e.py` as assigned below.

An independent read-only reviewer, who does not own source edits, reviews the exact final candidate and acceptance evidence. The reviewer owns only a separate review memo and, for a separately authorized authentic run, the generated review attestation; no source edits. The Owner decides implementation readiness and any later remote/merge action.

## Task 1: Versioned identity and real-session provenance context

**Files:** `generation_provenance.py` (create), `siglip2_native.py`, `model_space.py`, `tests/test_siglip2_session.py`, `tests/test_model_space.py`.

**Interfaces:**

- `build_generation_spec(space, *, sampling_interval_seconds, schema_version=1, provenance_contract_version=None) -> GenerationSpec`; schema v1 uses the byte-for-byte existing ID formula, while v2 includes schema version 2 and provenance version 1 in `generation_id`. In both versions `space_id` remains derived only from `SemanticSpace`.
- `GenerationProvenanceContext` is constructed only from a validated `AuthenticSiglip2Session` and contains model/runtime identity needed for an index receipt; do not expose a boolean marker as proof.
- `GenerationArtifactReceipt` is written to `<generation_root>/generation-provenance.json` and records schema/provenance versions, generation and semantic/sampling identities, model/runtime evidence, committed geometry, and file digests for exact `manifest.json`, checkpointed `index.sqlite`, and committed `vectors.f32`. It is provisional.
- `GenerationReviewAttestation` is produced separately by the read-only reviewer after independently recomputing artifact hashes and reviewing runtime/source evidence; it binds the provisional receipt digest, generation identity, recomputed hashes, reviewer identity and Owner approval reference. Store it at `<generation_root>/generation-attestation.json`. The Owner supplies this file's expected SHA-256 to query/resume; it is the out-of-band operational trust input, not a signature.

- [ ] Write tests showing schema-v2 authentic generation ID differs from authentic-looking v1 with identical `SemanticSpace` and sampling; assert semantic-space ID equality.
- [ ] Run `pytest experiments/persistent_local_index/tests/test_model_space.py -q` and `pytest experiments/persistent_local_index/tests/test_siglip2_session.py -q`; confirm the new tests fail for the missing version/context behavior.
- [ ] Add the smallest versioned dataclass/helper definitions and v1/v2 validation in the named files; preserve schema-v1 parse behavior.
- [ ] Ensure same-space v1 and v2 siblings may coexist without auto-mixing; reject cross-space siblings as before.
- [ ] Test that session provenance context requires the concrete validated authentic session and matches its profile/model identity; injected fake session is refused.
- [ ] Re-run the two focused suites; expected: new and prior tests pass, SigLIP1 v1 identity is unchanged.

## Task 2: Stable artifact finalization and write/resume gates

**Files:** `generation_provenance.py`, `storage.py`, `indexer.py`, `tests/test_storage.py`, `tests/test_indexer.py`.

**Interfaces:**

- `finalize_generation_receipt(paths, spec, runtime_context) -> GenerationArtifactReceipt` runs only after writer transactions close under the exclusive lock.
- `verify_generation_attestation(paths, expected_attestation_sha256, *, allow_legacy=False) -> VerifiedGenerationAttestation` verifies the expected digest, receipt binding and exact current bytes before returning an internal verified result. For legacy exception use, require contemporaneous independently sourced evidence binding the exact artifacts; the current 2026-11-14 receipt does not satisfy this contract.
- `index_inputs(..., provenance_context=None, base_attestation_sha256=None)` requires an authentic context for schema v2 and a verified base attestation before resuming/appending an existing v2 generation.

- [ ] Add temporary-index tests for stable manifest/SQLite/vector digests, reviewer-attestation binding and exact row/byte geometry.
- [ ] Add tests with WAL activity, stale WAL, vector tail, partial commit, altered artifact bytes, wrong generation ID and attestation digest; assert deterministic refusal and no writes on invalid base attestation.
- [ ] Run focused storage/indexer tests and capture the expected RED cases.
- [ ] Implement v2 write gates, checkpoint/close SQLite before hashing, require no WAL ambiguity, and bind only committed vector bytes; keep v1 SigLIP1 behavior on existing path.
- [ ] Require `base_attestation_sha256` and exact byte verification before opening an existing v2 generation for resume/append. Refuse unverified partial state without changing it; document fresh `--index-root` as the retry path.
- [ ] Ensure interrupted unverified v2 state is preserved and cannot resume. Report `UNVERIFIED_GENERATION_FOR_RESUME`; a retry uses a fresh explicit index root.
- [ ] Re-run focused storage/indexer suites; expected: v2 receipt hashes verify after close, invalid/stale state refuses without altering files, existing v1 tests pass.

## Task 3: Query selection and pre-model trust verification

**Files:** `cli.py`, `search.py`, `storage.py`, `tests/test_search.py`, `tests/test_cli_e2e.py`.

**Interfaces:**

- Add `--generation-attestation-sha256` for authentic SigLIP2 query and base resume. It is the Owner-supplied expected digest of the separately produced reviewer attestation, which itself binds the provisional receipt and exact artifact bytes. Reject absence/invalid form before `_build_text_embedder` or any mutation.
- Query candidate selection considers semantic compatibility separately from trust eligibility. It chooses only the unique candidate whose exact generation ID and bytes match the supplied approved attestation; if none or multiple match, refuse.
- Legacy exception is read-only and requires an externally reviewed attestation binding exact current manifest, SQLite and vectors. Never infer it from generation ID, row count, file size or old manifest fields.

- [ ] Add fake legacy v1 fixture with authentic-looking identity; assert authentic query rejects before text-embedder factory call.
- [ ] Add v2 fixture with exact verified reviewer attestation; assert selection succeeds; missing, copied, malformed, stale or hash-mismatched attestation refuses before model factory call.
- [ ] Add coexistence case containing legacy v1 plus new v2 of the same `SemanticSpace`; assert only receipt-bound v2 can be selected.
- [ ] Add historical `83d78495…` receipt-shaped fixture without artifact hashes; assert refusal, with all fixture bytes unchanged.
- [ ] Run focused search/CLI tests and capture RED.
- [ ] Implement read-side verification before embedder construction, preserving existing SigLIP1 and synthetic query paths.
- [ ] Refuse legacy v1 authentic-looking generations by default. Permit only a separate exact-byte legacy receipt whose contemporaneous evidence binds the same historical artifact; never promote the 2026-11-14 size/ID-only receipt.
- [ ] Re-run focused suites; expected: all trust refusals occur before text-model construction, verified v2 query fixture proceeds, SigLIP1 behavior remains unchanged.

## Task 4: Regression, adversarial coverage and independent review

**Files:** only the named test files above; add no additional source file unless a reproducible defect requires a separate Owner decision.

- [ ] Run all `experiments/persistent_local_index/tests/` suites using the already-installed compatible environment; no package installation.
- [ ] Confirm exact branch/base, diff inventory and no unrelated tracked/untracked changes; preserve `.trail/.gitignore`.
- [ ] Have an independent read-only reviewer audit the exact source SHA, test outputs, provisional-receipt/reviewer-attestation ordering, fake refusal, legacy compatibility and crash behavior. Reviewer must independently recompute artifact hashes for any later authorized authentic generation and explicitly distinguish operational assurance from cryptographic attestation and malicious-host exclusions.
- [ ] Stop before commit/push/merge. Return the exact candidate SHA, review memo and unresolved failures to the Owner for disposition and any separate publication authorization.

## Acceptance criteria

- New authentic SigLIP2 schema-v2 IDs differ deterministically from ambiguous v1 IDs without changing `SemanticSpace` fields or SigLIP1 identity.
- Fake/injected runtime cannot produce a v2 authentic provenance context.
- Writes, resume/append and queries enforce their respective gates before mutation or model construction.
- Receipt binds finalized manifest, checkpointed SQLite state and exact committed vector payload; no circular hashes, leftover WAL ambiguity or uncommitted tail is accepted.
- Current query recomputes hashes and requires the Owner-supplied expected reviewer-attestation digest.
- Legacy generation reuse requires independent exact-byte evidence; the historical receipt alone is refused for current reuse but remains unchanged as historical acceptance evidence.
- Missing/corrupt/ambiguous/interrupted state fails closed and remains on disk.
- All focused and broader index tests pass; independent reviewer reports no blocker.
- No cryptographic-authenticity claim, model inference, media access, Gate promotion, merge, push or implementation beyond separately authorized files/scope.
