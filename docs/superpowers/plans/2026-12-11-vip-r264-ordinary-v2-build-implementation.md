# Ordinary V2 BUILD Boundary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one production ordinary V2 video-index BUILD route that consumes exact independently authorized prepared windows, seals an unadmitted revision for separate inspection/attestation, then relies on existing ordinary admission and R261 serving.

**Architecture:** Add one closed `ORDINARY_V2_BUILD` proof and purpose-separated one-use reservation/preconstruction binding. Compose the existing low-level direct-modality V2 loader and video persistence/finalization path; independently inspect sealed output without model reload; retain ordinary admission and serving as separate downstream states. Add a versioned closed exact-query serving scope checked inside the shared verified child session before query encoding or query debit.

**Tech Stack:** Python 3.13; existing source-authority signed canonical JSON envelopes; existing EG2 direct-modality V2 loader; SQLite/video persistence, seals and durable filesystem reservations; pytest model-free doubles. Do not add dependencies.

**Spec:** [R263 Ordinary V2 Build Boundary Design](docs/superpowers/specs/2026-12-11-vip-r263-ordinary-v2-build-boundary-design.md), approved with binding R263-A02 amendments in the Principal Architect conversation.

## Global Constraints

- Preserve the current R261 serving implementation, legacy signed payload canonical bytes, ordinary source-rights/output-attestation semantics and pilot/exploratory behavior.
- Add no PKI, trust root, signer service, registry, indexing engine, vector store, provider, download, background service, batch scheduler, archive resume, GUI or general multi-user mechanism.
- All new qualification in this plan is decomposed, model-free and nonqualifying; test doubles must be refused by production entrypoints.
- The initial signed workload has one source and three ordered windows, but reusable persistence code must enforce signed workload contents rather than hardcode S07 or a count of three.
- Bind ordered window fingerprints, prepared-frame identities, source-native PTS/timebase evidence, workload/source rights, app/runtime/model/profile identities, attempt, canonical output root, reservation, validity/status and resource ceilings. Never infer VFR frame locations from nominal FPS.
- Proposed BUILD ceilings (1 model load, 3 encoded inputs, 120 seconds, 4 GiB RSS, 8 GiB MPS driver memory, 256 MiB temporary storage) are planning values only. They do not authorize actual operations. Keep BUILD and SERVE budgets separate.
- Consume durable authority before model construction; never refund it or automatically retry after consumption. Preserve failed/partial output without sealing/admitting it as complete.
- Independent output inspection is read-only, observes a stable sealed but unadmitted artifact set, and has no signing or admission authority. Integrity/provenance checks do not establish semantic retrieval quality.
- Exact-query commitment: `schema_id = vip07.local-v2-exact-query.v1`; `algorithm = SHA-256`; `digest = SHA256(b"VIP07:LOCAL-V2-EXACT-QUERY:v1\\x00" + exact_query_utf8_bytes)`. No trim, case-fold, whitespace rewrite or Unicode normalization. Malformed UTF-8/surrogates fail closed. The hash is guessable for predictable queries and is neither encryption nor anonymization.
- Query comparison belongs in the shared verified child session before query encoding and query budget debit. Invalid query refusal cannot claim to undo model/session construction resources already consumed.
- No model weights, protected or real media, operational trust activation, real BUILD, real admission, provider call, GUI, production, canonical-main integration or Gate promotion is authorized by this plan.

**Test command/environment for future implementation:** reuse the already
verified persistent runtime and R215 MCP test packages; do not install or
download. Set `VIP_TEST_PYTHON` to
`/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`
and `VIP_TEST_PYTHONPATH` to
`$PWD/src:$PWD/experiments:$PWD/experiments/persistent_local_index/tests:$PWD/tests/vip_fvs/unit:/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/lib/python3.13/site-packages`.
For each exact test path listed below, run:

```bash
PYTHONPATH="$VIP_TEST_PYTHONPATH" uv run --offline --no-project --python "$VIP_TEST_PYTHON" --with-requirements requirements/gate0.lock python -m pytest -q -ra <exact-test-paths>
```

If either pinned local runtime is unavailable, record the exact missing identity
and use the authorized local recovery ladder; do not silently substitute a
different Python/runtime or fetch dependencies.

## Review Focus

- Cross-purpose or replayed BUILD reservation must be refused before any physical constructor; tests must exercise purpose-domain separation and paired-process contention in Task 2.
- A legacy serving grant or malformed/new query schema must not authorize the restricted one-query session; tests must preserve old canonical signing bytes and prove zero query encoder calls/debit in Task 1 and Task 5.
- A builder-mutated manifest must not define its own expected output; inspector tests must take expectations from separately pinned proof/workload commitments in Task 4.
- A stable-looking but changing/unsafe output tree, SQLite sidecar, extra file or pre-existing admission must not be attested; tests must race/alter artifacts around inspector lock and descriptor checks in Task 4.
- A cryptographically intact index can still be semantically poor or fail to have been generated by the claimed runtime; receipt/API assertions must keep deterministic integrity, execution provenance and empirical quality as distinct claims in Tasks 4 and 6.

---

## Future implementation file map

Only this plan document is writable during R264. After Architect adjudication and a separate implementation grant, the proposed implementation files are:

| Path | Responsibility |
|---|---|
| `src/vip_fvs/source_authority/contracts.py` | Add closed `OrdinaryV2BuildScope` and `LocalV2ServingExactQueryScope`; version-discriminate the latter while retaining the exact legacy serving schema/signing bytes. Add purpose/type/field maps and expected-scope unions. |
| `src/vip_fvs/ordinary_v2_build_authority.py` | Verify production BUILD release against existing `LocalV2TrustSnapshot`; define immutable verified release and purpose-domain-separated durable one-use reservation. Never call pilot authority. |
| `src/vip_fvs/eg2_candidate_identity.py` | Add immutable `OrdinaryV2BuildPrecallBinding`, canonical parser/loader and verifier; retain historical and Local V2 serving binding behavior. |
| `src/vip_fvs/eg2_model_loader.py` | Permit only the exact verified ordinary BUILD binding through the existing direct-modality V2 preconstructor boundary; preserve one shared physical model construction and all legacy/serving branches. |
| `src/vip_fvs/ordinary_v2_build.py` | Thin ordinary-only orchestration from verified rights/release through reserve, one load, ordered VIDEO_WINDOW encode/append, finalization and sealed-unadmitted receipt. |
| `src/vip_fvs/ordinary_v2_output_evidence.py` | Read-only ordinary sealed-output inspector using neutral persistence validation primitives, stable locked artifact observation and independently supplied expectations. No signer, admission or pilot scope. |
| `src/vip_fvs/local_v2_authority.py` | Parse/verify the new exact-query serving scope as a separate versioned type without changing legacy grant bytes; existing serving construction reservation remains serving-only. |
| `src/vip_fvs/local_v2_session.py` | Enforce the exact signed query commitment in the trusted shared child before encoder and query-budget debit; reject legacy scope for the restricted session. |
| `tests/vip_fvs/unit/test_source_authority_contracts.py` | Closed BUILD/query schema, canonical serialization, old serving schema signature-byte compatibility and purpose mismatch regressions. |
| `tests/vip_fvs/unit/test_ordinary_v2_build_authority.py` | Production/test-only proof classification, rights binding, expiry/revocation, BUILD reservation domain separation and process races. |
| `tests/vip_fvs/unit/test_eg2_candidate_identity.py` | BUILD precall binding exact shape, digest, path, substitution, immutability and legacy compatibility. |
| `tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py` | Isolated positive direct-modality loader construction reaching injected physical constructor once; refusal matrix proves pre-call checks. No weights. |
| `tests/vip_fvs/unit/test_ordinary_v2_build.py` | Orchestration contract, exactly scoped window encoding/persistence/finalization, budgets, partial output, termination and production refusal. |
| `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py` | Stable read-only inspection, independent expectations, tampering/extra/sidecar/symlink/pre-admission refusal; no model reload. |
| `tests/vip_fvs/unit/test_local_v2_authority.py` | Versioned query scope verification and old/new serving grant separation. |
| `tests/vip_fvs/unit/test_local_v2_session.py` | Shared child exact-query commitment match and pre-encode/pre-debit mismatch refusal. |
| `experiments/persistent_local_index/tests/test_video_persistence.py` | Only if inspector-safe stable file inventory needs a regression at the storage primitive; do not change index format or pilot behavior. |
| `experiments/persistent_local_index/tests/test_ordinary_v2_admission.py` | Ensure ordinary publication/reader continue refusing test-only proofs and accept only independently inspected production attestation commitments. |
| `tests/vip_fvs/integration/test_ordinary_v2_build.py` | Model-free integration of proof → reservation → shared loader seam → persistence/seal → independent inspection; assert no admission/capability until later independent proof publication. |
| `tests/vip_fvs/integration/test_local_v2_product_serving.py` | Only exact-query scope startup/refusal propagation through common transport contract; retain existing CLI/MCP/bridge authority isolation. |

Do not modify `src/vip_fvs/pilot_runtime.py`, `src/vip_fvs/pilot_execution.py`, `src/vip_fvs/pilot_index.py`, `src/vip_fvs/pilot_output_evidence.py`, or historical qualification implementations. Read them as references only where useful. Reuse neutral storage validators, not pilot authority/evidence semantics. If inspection finds unavoidable shared-contract changes outside this map, stop that affected slice and request a path-specific Architect amendment rather than widening silently.

## Interfaces frozen for implementation

1. `OrdinaryV2BuildScope`: frozen dataclass with exact closed fields for `schema_id`, `source_id`, `source_revision`, `source_sha256`, `source_rights_grant_sha256`, `workload_sha256`, ordered window fingerprints and prepared-frame IDs, PTS/timebase evidence digest, app commit/tree and implementation digests, pinned model/runtime/profile/config digests, `attempt_id`, `reservation_id`, canonical absolute `output_root`, `generation_id`, `revision_id`, `valid_from`, `expires_at`, status-snapshot digest and typed ceilings. `max_model_loads` is exactly `1`; all ceiling values are positive exact integers (bool rejected). Allowed operation tuple is exactly `("ORDINARY_V2_BUILD",)`.
2. `VerifiedOrdinaryV2BuildRelease`: sealed immutable object produced only by the existing signed-envelope verifier with the independently loaded trust snapshot; contains the parsed production proof, canonical envelope digest, status/revocation facts and validated scope. TEST_ONLY proof classification must remain unconstructible as production authority.
3. `reserve_ordinary_v2_build(release, *, reservation_root, now_utc) -> OrdinaryV2BuildReservation`: atomically writes one purpose-domain-separated consumption record with no-follow/regular-file/lock guarantees, validates scope and current authority, and returns a sealed reservation object only once. No refund API.
4. `OrdinaryV2BuildPrecallBinding.from_mapping(mapping)`, `.from_json(raw)`, `.canonical_record()`, `.sha256`, and `validate_ordinary_v2_build_binding(binding, *, expected_digest, expected_values, release, reservation, now_utc)`: exact closed immutable binding consumed by `load_controlled_local_eg2_runtime(... representation_version="direct-modality-v2", direct_modality_identity=..., precall_binding=...)`. Physical-constructor invocation occurs only after this validator and final reservation/status check.
5. `build_ordinary_v2_video_index(*, source_rights_proof, build_release, trust, workload, runtime_factory, index_root, reservation_root, evidence_root, now_utc, resource_sampler) -> OrdinaryV2BuildReceipt`: validates and reserves once, obtains the qualified `VIDEO_WINDOW` runtime from the shared controlled loader, verifies each exact ordered prepared-window identity before encoding, appends each once, finalizes one immutable revision, and returns a receipt identifying a sealed-unadmitted output. No model load when expected identities or authority fail. Runtime factory is test seam only and is rejected unless an explicitly test-local nonqualifying mode is enabled; production path cannot receive test doubles.
6. `ObservedOrdinaryV2BuildOutput` is immutable and inspector-issued, carries exact generation/revision, workload/attempt/reservation commitments, stable artifact inventory and structural observations, and no signing/admission capability. `inspect_sealed_ordinary_v2_build_output(paths, *, expected_scope, independently_pinned_workload, source_rights_proof, now_utc) -> ObservedOrdinaryV2BuildOutput` reads no media/model, takes expected values independently from signed inputs, requires no ordinary admission, and refuses unsafe/unstable/extra/sidecar/incomplete/already-admitted output.
7. `ExactQueryCommitment(schema_id="vip07.local-v2-exact-query.v1", algorithm="SHA-256", digest=<64 lowercase hex>)`: new closed serving scope only. Keep legacy `LocalV2ServingScope` parse and historical signing bytes unchanged. The restricted session accepts only the new scope. Comparison is SHA-256 over the exact UTF-8 query bytes prefixed by `b"VIP07:LOCAL-V2-EXACT-QUERY:v1\\x00"`; mismatch or invalid encoding returns the existing structured refusal before encoder invocation and query debit.

## Dependency order and ownership

R264 execution is a plan only; these are proposed later implementation slices and exact dependency edges. The main Controller remains sole integrator and retains the writer lease. Do not start source writes until the Architect separately authorizes implementation and grants these exact paths.

| ID | Slice / exclusive write ownership | Depends on | Output |
|---|---|---|---|
| I1 | Source authority contracts + schema tests: `contracts.py`, `test_source_authority_contracts.py` | None | Closed BUILD purpose and versioned exact-query scope with compatibility tests. |
| I2 | BUILD release/reservation: `ordinary_v2_build_authority.py`, its unit test | I1 | Verified proof and single-use reservation API with process-race tests. |
| I3 | BUILD precall binding: `eg2_candidate_identity.py`, its unit test | I1, I2 interface freeze | New binding and pure pre-call verifier; old validator cases unchanged. |
| I4 | Low-level loader seam: `eg2_model_loader.py`, loader-specific unit test | I3 | Actual shared loader path reaches a constructor double exactly once; every mismatch fails before it. |
| I5 | BUILD orchestrator: `ordinary_v2_build.py`, its unit test | I2–I4 | Exact authorization-to-sealed-unadmitted orchestration through existing persistence. |
| I6 | Neutral sealed-output inspector: new inspector and unit test | I1, existing persistence validators | Stable independently expected output observations; no pilot authority and no signing. |
| I7 | Query authority/session: `local_v2_authority.py`, `local_v2_session.py`, their tests | I1 | Exact-query check before encode/debit; legacy scope cannot authorize restricted session. |
| I8 | Ordinary admission regressions: admission and persistence test files only if needed | I5–I6 | Separate production output attestation precedes ordinary admission; TEST_ONLY still fails. |
| I9 | Integrated model-free qualification, integration tests | I1–I8 | Decomposed positive and negative end-to-end contract proof; no actual model/media. |
| I10 | Focused independent review, justified repair and final receipts | I9 exact candidate | Immutable candidate disposition and exact final evidence. |

I1 can be developed before I2–I6; I7 is an independent implementation slice after I1's scope interface is frozen. I2/I3/I7 must not edit the same shared contract files concurrently; a single serialized contract owner integrates I1. I4 follows I3; I5 follows I2/I3/I4; I6 can proceed independently after interface freeze. I8 follows I5/I6; I9 follows all. Review is asynchronous after a complete immutable candidate; unrelated READY tasks continue. Native-parallel execution, if separately authorized and supported, must use compliant fresh native threads, exclusive paths and verified bases; do not substitute `spawn_agent` or shared-checkout writers.

## Tasks

### Task 1: Freeze new closed authority scope schemas

**Files (future implementation):**
- Modify: `src/vip_fvs/source_authority/contracts.py`
- Test: `tests/vip_fvs/unit/test_source_authority_contracts.py`

**Interfaces:** Produces `OrdinaryV2BuildScope`, `LocalV2ServingExactQueryScope`, a closed exact-query commitment value, and purpose/schema dispatch. Legacy `LocalV2ServingScope` and canonical signing bytes stay byte-for-byte stable.

- [ ] Add contract tests proving old serving scope round-trips to the exact existing bytes and remains classified legacy; add tests proving only the new versioned exact-query scope accepts exactly the query commitment fields, wrong fields/purpose/schema reject, and bool/nonpositive limits reject.
- [ ] Run: the exact test command above for `tests/vip_fvs/unit/test_source_authority_contracts.py`.
- [ ] Implement closed dataclasses and explicit schema discriminator without making a legacy grant authorize the restricted first session.
- [ ] Re-run the contract test file; expect all existing and new tests to pass and historical expected signing bytes unchanged.

### Task 2: Verify production BUILD release and durable one-shot reservation

**Files (future implementation):**
- Create: `src/vip_fvs/ordinary_v2_build_authority.py`
- Create: `tests/vip_fvs/unit/test_ordinary_v2_build_authority.py`

**Interfaces:** Consumes Task 1 types and existing independently verified trust snapshot/source-rights proof. Produces sealed `VerifiedOrdinaryV2BuildRelease`, `OrdinaryV2BuildReservation`, and `reserve_ordinary_v2_build(...)`.

- [ ] Write failing proof tests for wrong purpose, TEST_ONLY issuer/proof, trust/status mismatch, source-rights digest or READ_FOR_INDEX mismatch, workload/window/PTS/root/app/runtime/profile/ceiling mismatch, expiry/revocation, duplicate use and reservation-path substitution.
- [ ] Run focused test and confirm each invalid case fails closed before reservation/constructor; confirm the valid TEST_ONLY fixture is not promoted to production authority.
- [ ] Implement exact signed release verification through the existing verifier, plus atomic durable reservation domain-separated by `ORDINARY_V2_BUILD` and reservation schema; use a consumed record that is never refunded.
- [ ] Write a paired-process contention test: exactly one reservation succeeds; a second process and serving-purpose replay refuse. Run that test in isolation and expect one winner.
- [ ] Run full new module tests plus `tests/vip_fvs/unit/test_local_v2_authority.py` and `tests/vip_fvs/unit/test_pilot_execution.py`; existing serving/pilot reservation behavior remains unchanged.

### Task 3: Add immutable BUILD preconstruction binding

**Files (future implementation):**
- Modify: `src/vip_fvs/eg2_candidate_identity.py`
- Test: `tests/vip_fvs/unit/test_eg2_candidate_identity.py`

**Interfaces:** Consumes verified release/reservation identity. Produces `OrdinaryV2BuildPrecallBinding.from_mapping/from_json`, canonical record/digest and validator. Historical candidate and R261 serving binding APIs remain unchanged.

- [ ] Add failing tests for unknown/missing keys, noncanonical JSON, duplicate keys, mutated digest, historical binding substitution, serving binding substitution, attempt/workload/root/resource/source-frame/PTS mismatch, invalid UTF-8, path traversal/symlinks where applicable and mutation between initial and preconstructor validation.
- [ ] Run: the focused new test names and the complete `tests/vip_fvs/unit/test_eg2_candidate_identity.py`; confirm RED on missing binding API and mismatch predicates.
- [ ] Implement sealed canonical binding/parser and validator against independently pinned scope/release/reservation values; revalidate expiry/status and reservation immediately before loader constructor boundary.
- [ ] Re-run the file and expect all historical + new binding regressions to pass.

### Task 4: Route ordinary BUILD through the real shared low-level loader

**Files (future implementation):**
- Modify: `src/vip_fvs/eg2_model_loader.py`
- Create: `tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py`

**Interfaces:** Consumes Task 3 binding. Extends `load_controlled_local_eg2_runtime()` with a type-specific ordinary BUILD validation branch for `direct-modality-v2`; still calls the existing constructor exactly once. Does not add/alter `load_controlled_local_eg2_v2_runtime()` serving behavior.

- [ ] Write failing tests that call the actual shared loader with local fake Torch/SentenceTransformer seams and a valid nonqualifying BUILD binding, assert one physical-constructor-double invocation, and assert mismatches/test-only grant/runtime double production routes fail before the constructor tripwire.
- [ ] Run the focused test and demonstrate it traverses the actual loader control flow rather than constructing a separate fake loader/session.
- [ ] Add the type-specific branch preserving identity/profile/config checks and a final authority/reservation validation immediately before the constructor call.
- [ ] Run the new loader suite, `tests/vip_fvs/unit/test_eg2_candidate_identity.py`, and directly affected `tests/vip_fvs/unit/test_eg2_qualification.py`; expect historical paths unchanged and one shared loader construction only.

### Task 5: Compose bounded BUILD persistence and supervision

**Files (future implementation):**
- Create: `src/vip_fvs/ordinary_v2_build.py`
- Create: `tests/vip_fvs/unit/test_ordinary_v2_build.py`

**Interfaces:** Public `build_ordinary_v2_video_index(...) -> OrdinaryV2BuildReceipt`; internal test seams explicitly TEST_ONLY/nonqualifying. Reuses `VideoBuildSpec`, `build_video_identity()`, `video_revision_paths()`, `open_video_revision()`, `append_video_window()`, `begin_video_finalization()` and `resume_video_finalization()`.

- [ ] Add failing orchestrator tests proving rights and BUILD release checks precede reserve/constructor, reserve precedes one constructor, windows are processed in signed order exactly once, there are zero text/query calls, exact input/deadline/resource ceilings hold, and invalid/expired/revoked/extra/incomplete window data refuses without a complete seal/admission.
- [ ] Run targeted tests and confirm RED on missing orchestration path; use only local synthetic prepared records and explicit nonqualifying doubles.
- [ ] Implement the thin controlled lifecycle, source-native PTS/timebase/window identity validation, existing persistence composition, resource sampling, bounded shutdown and sealed-unadmitted receipt. Preserve partial failed output and consumed reservation; never auto-retry or publish admission.
- [ ] Test premature finalization, exception during each window, process termination, budget exhaustion, duplicate input, unexpected input, source mutation and cancellation; assert no ordinary admission receipt/capability is emitted.
- [ ] Run `tests/vip_fvs/unit/test_ordinary_v2_build.py`, `experiments/persistent_local_index/tests/test_video_persistence.py`, and existing relevant pilot tests; expect frozen persistence and pilot behavior to pass.

### Task 6: Independently inspect stable sealed output without model or admission

**Files (future implementation):**
- Create: `src/vip_fvs/ordinary_v2_output_evidence.py`
- Create: `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py`

**Interfaces:** Produces immutable inspector-issued `ObservedOrdinaryV2BuildOutput` through `inspect_sealed_ordinary_v2_build_output(...)`. Reuses neutral `_validate_seal_payload()` and stable writer-lock/storage validation as patterns only; no pilot scope. Expected source/workload/build values arrive independently from proof inputs.

- [ ] Write failing tests for missing, extra, tampered, symlinked, unsafe-path, changing, sidecar, incomplete, wrong namespace, wrong workload, wrong app/runtime/profile, bad seal and pre-existing ordinary admission. Assert no model loader, signer, admission publisher or source-media reader is called.
- [ ] Run the focused tests; confirm they establish inspector behavior over already sealed synthetic persistence fixtures only.
- [ ] Implement locked stable inventory observation with descriptor/byte identity, rehashing, schema/coverage/manifest-database-vector reconciliation, independently supplied expectations, and strict refusal of unstable/unexpected files or SQLite sidecars.
- [ ] Assert output contains integrity and provenance observations but makes no semantic relevance/superiority claim and cannot sign or publish admission.
- [ ] Re-run the complete inspector suite and `tests/vip_fvs/unit/test_pilot_output_evidence.py`; expect pilot output contracts unchanged.

### Task 7: Add exact signed query commitment to the shared serving boundary

**Files (future implementation):**
- Modify: `src/vip_fvs/local_v2_authority.py`
- Modify: `src/vip_fvs/local_v2_session.py`
- Test: `tests/vip_fvs/unit/test_local_v2_authority.py`
- Test: `tests/vip_fvs/unit/test_local_v2_session.py`

**Interfaces:** Consumes Task 1 `LocalV2ServingExactQueryScope`; shared child validates exact query bytes using the fixed schema/domain/digest before encoder and query budget debit. The transport does not define the authorized query.

- [ ] Add verifier tests for legacy serving grant still parsing but being denied for the restricted exact-query session; new versioned signed scope verifies while preserving old canonical bytes.
- [ ] Add session tests for exact allowed query and altered character, added/removed whitespace, case change, NFC/NFD equivalent text, malformed surrogate and missing commitment; assert zero encoder calls and zero query debit for every refusal.
- [ ] Implement one helper that strict-encodes the exact string as UTF-8 (rejecting malformed surrogate), computes `SHA256(b"VIP07:LOCAL-V2-EXACT-QUERY:v1\\x00" + raw_bytes)`, and constant-time compares to signed digest before query normalization/encode/accounting.
- [ ] Re-run both unit files and `tests/vip_fvs/integration/test_local_v2_product_serving.py`; assert existing CLI/MCP/bridge startup still shares authority and shutdown behavior.

### Task 8: Preserve ordinary admission separation and test-only refusal

**Files (future implementation):**
- Test: `experiments/persistent_local_index/tests/test_ordinary_v2_admission.py`
- Modify only if required: `src/vip_fvs/ordinary_v2_admission.py`

**Interfaces:** Consumes the sealed-output observation plus independently signed production `ORDINARY_V2_OUTPUT_ATTESTATION`; continues using `publish_ordinary_v2_video_admission()` and `read_admitted_ordinary_v2_video_revision()`.

- [ ] Add failing regressions for inspection-only output, unsigned/test-only output, mismatched inspector inventory, source rights, build attempt, generation/revision, seal, app/runtime/model/profile, duplicate admission and test-only reader capability.
- [ ] Implement only the smallest publisher/reader contract bridge needed to accept the existing production proof semantics; do not let inspector produce signatures or capabilities.
- [ ] Run the admission test module and `experiments/persistent_local_index/tests/test_video_persistence.py`; expect test-only refusal and existing admission/read invariants unchanged.

### Task 9: Integrated decomposed model-free qualification and candidate freeze

**Files (future implementation):**
- Create: `tests/vip_fvs/integration/test_ordinary_v2_build.py`
- Modify only exact focused tests from Task 1–8 when an integrated contract gap is reproduced.

- [ ] Add an integrated fixture that verifies test proofs/rejections; separately exercises the positive shared-loader constructor double; runs actual orchestration with test-local substitutes; verifies sealed output read-only; confirms no admission until independent proof; and separately tests shared-session exact query enforcement.
- [ ] Assert process reservation races, deadline expiry, failure preservation/no refund, orderly termination, output tampering refusal, source immutability and `NOT_OBSERVED` treatment of semantic quality.
- [ ] Run the integrated module and all affected unit suites from Tasks 1–8 with the pinned offline V2 Python environment; record exact commands, interpreter/runtime identity, env/PYTHONPATH, exit codes, counts, skipped/deselected tests, and that no model/media/trust activation occurred.
- [ ] Confirm R261 and pilot frozen test selections pass. Run `git diff --check`, `bash scripts/verify-workspace.sh`, and a scoped tracked-file secret audit; report context-dependent verifier failures without hiding them.
- [ ] Freeze one immutable signed candidate SHA/tree. Do not amend or move the review target; any repair creates a successor candidate.

### Task 10: Independent review, justified repair, and final evidence

**Files (future implementation):**
- Create: `docs/agent-runs/2026-12-09-r193-runtime-readiness/R264_ORDINARY_V2_BUILD_IMPLEMENTATION_RECEIPT.md`
- Exact code/test files authorized by the later implementation grant only.

- [ ] Request focused independent code review against the immutable candidate, emphasizing purpose separation, schema backward compatibility, preconstructor authorization, process-safe reservation, stable unadmitted inspection, no-test-authority production admission and exact-query zero-debit refusal.
- [ ] For any material finding, write a deterministic regression first, diagnose the cause, make the smallest authorized repair and publish a new immutable candidate. Re-run affected and complete planned suites; obtain review of the exact successor SHA.
- [ ] Publish a signed substantive candidate and a signed final receipt with exact SHAs/trees, review disposition, tests and environment, artifact semantics, unresolved source/retention/issuer decisions, outstanding operational holds and explicit statement that model-free success is not real retrieval qualification.
- [ ] Do not start any actual model, media, trust activation, real index/admission or serving operation. Submit the final immutable candidate and receipt to the Architect for adjudication; implementation completion is not an operational release.

## Operational prerequisite matrix (not granted by this plan)

| Predicate | Current state | Required before an actual operation |
|---|---|---|
| Ordinary V2 BUILD software boundary | Missing; this plan is not implementation approval | Architect must separately authorize exact implementation paths after reviewing this plan. |
| Source-use rights for persistent indexing and local product search | Pending | Owner/rightsholder decision plus separately verified source-rights proof and any third-party consent/lineage evidence. |
| Local recipients, privacy and retention | Pending | Owner decision; no default in this plan is operational authority. |
| Issuer/key custody and authority provenance | Not established | Independently named issuer/key custodian, out-of-band provenance and status/revocation responsibilities. Controller must not generate or hold private keys. |
| Trust config, fixed verifier/helper and anti-rollback/status freshness | Not established | Separate approved trust configuration and verified local deployment/protection. No activation under this plan. |
| Independent output attester and approval | Not established | Reviewer separate from builder/Controller; inspect exact stable unadmitted inventory, then separately sign the output attestation. |
| BUILD release | Not issued | Independent issuer signs one attempt, exact workload/app/runtime/root/reservation/status and separately reviewed ceilings. |
| Ordinary admission | Not present | Only after sealed output independently attested under production proof and existing publisher/reader accept it. |
| Serving release | Not issued | Separate issuer approval pins admitted snapshot and exact query commitment, attempt, namespace, expiry and SERVE ceilings. |
| Real semantic quality | Not established | Separately authorized evaluation with suitable relevance judgments. R256's three affirmative unblinded judgments are nondiscriminating. |

## Plan self-review

- **Spec coverage:** BUILD authority, source rights, reservation, shared loader, existing persistence/finalization, output inspection, admission, exact query, decomposed qualification, path control, independent review, publication, operational dependencies and all holds have explicit tasks or matrix rows.
- **Step granularity:** Each checkbox specifies a test, implementation result, or exact verification command/output; no step authorizes real model/media execution.
- **Type consistency:** Release, reservation, precall binding, orchestrator receipt, inspector observation and exact-query commitment are defined before downstream use.
- **Review focus:** The five highest-risk boundary failures each map to named regression tasks.
- **Proportion:** Ten independently reviewable units cover the separate authority/schema, loader, orchestration, inspection, query, admission and integrated-evidence seams without redesigning settled architecture.

## Approval handoff

This R264 document authorizes planning only. The Architect must adjudicate the signed plan and issue a separate exact-path implementation grant before any listed source/test path changes. Source rights, retention, issuer/trust deployment, actual model/media work and operational admission remain separate unresolved predicates.
