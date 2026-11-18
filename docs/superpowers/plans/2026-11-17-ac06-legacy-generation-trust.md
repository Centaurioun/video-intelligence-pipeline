# AC06 Legacy SigLIP2 Generation Trust Implementation Plan

> **Execution note:** This is a design-only plan. Before implementation, obtain a separate exact-scope Owner authorization and follow the repository orchestration policy then in force. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prevent ambiguous fake SigLIP2 vectors from passing authentic generation selection while retaining historical evidence and verified authentic compatibility.

**Architecture:** Keep semantic-space identity unchanged. New authentic SigLIP2 generations use schema v2 and immutable content-addressed provenance receipts/attestations; the exact checked `AuthenticSiglip2Session` is both the image encoder and provenance source. An independently reviewed attestation digest accepted by the Owner gates resume/append/query, and the verifier binds stable manifest, committed SQLite, and vector bytes.

**Tech Stack:** Existing Python CLI, dataclasses, `hashlib`, SQLite/WAL, file locks, NumPy, pytest. No new dependencies, signing framework, database, service, model inference, or protected media.

**Spec:** [2026-11-17 AC06 legacy generation trust design](../specs/2026-11-17-ac06-legacy-generation-trust-design.md)

## Execution authorization gate

This plan was authorized under `ODR-20261117-VIP-AC06-LEGACY-TRUST-DESIGN-01`. **It is not implementation authority.** Before any code or test edits, obtain a separate exact-path implementation grant, branch/base and expiry. No implementation, commit, push, PR update, merge, real index inspection, model operation, protected media, or Gate promotion is authorized by this plan.

## Implementation base and dependency order

The design was checked against PR #291's exact implementation candidate `ef3a4eb1b7f2763fcfa319332d1a44b4ed540412` (parent `0e6af30bb9d308305225683f5760d1f1b8bd2b25`), including `cli._build_image_embedder`, `_cmd_index`, `_cmd_query`, `indexer.index_inputs`, `storage.open_or_create_generation`/`WriterLock`, and `search.open_generation_for_query`/`query_generation`. This is the required implementation interface baseline; the open PR is not assumed merged or accepted.

Before implementation, fetch PR #291 and verify its remote head equals that exact SHA. If it is still open at that SHA, create the separately authorized implementation branch from that SHA and require a clean checkout at the verified base before the first write. If it has merged, proceed only from fetched `main` whose ancestry contains that exact SHA and whose relevant interfaces still match. If the PR head changed, was replaced, or the interfaces differ, stop as stale and obtain an Owner disposition; do not silently adapt this plan or implement on `c40a9336b86b70330fcda317155daa8f6b94dc4a`. Before each dependent write phase, recheck the fetched PR #291 head (or verified merge ancestry), `HEAD` ancestry against the selected base, expected branch/base, and authorized path set; after edits, require every diff path to remain within the separately authorized set. A failed external-head, ancestry, or interface check invalidates the task until reviewed.

Dependency order: (0) verify base and current interfaces; (1) add v2 identity plus one session-bound encoder capability; (2) add same-space sibling isolation and read-only preflight before writes; (3) add immutable receipt/attestation lifecycle and exclusive/shared locks; (4) bind exact attestation-selected generation and defer text-model construction until read trust passes; (5) run regressions and independent exact-diff review. Do not parallelize these dependent source changes.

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
- Prior Owner execution authorization permits the bounded run only; subsequent Owner artifact acceptance is a separate decision over the reviewer attestation digest. Neither decision is embedded as the other's future approval reference.
- Synthetic tests may inject a test-only allow/deny decision at the verifier seam to test ordering. That test sentinel cannot be serialized, accepted by the production verifier, or used to mint production-valid authentic receipts/attestations.
- Authentic trust checks occur before `open_or_create_generation`, lock-file creation, SQLite write-open, directory creation, manifest/vector touch, or any other v2 write-side filesystem mutation.
- Existing v2 query holds a shared generation lock from before trust/artifact reads through SQLite metadata reads, vector memmap scoring and query completion; append holds the exclusive lock from base-attestation verification through finalization.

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
- Modify `experiments/persistent_local_index/siglip2_native.py`: use the concrete checked session as the image encoder and provenance source; do not allow a context from one session to accompany an unrelated callable.
- Modify `experiments/persistent_local_index/model_space.py`: v2 provenance contract/version in generation spec and manifest, deterministic v2 ID derivation, backward reading of v1 without treating it as trusted.
- Modify `experiments/persistent_local_index/storage.py`: narrowly allow one same-space/same-sampling v1/v2 pair while continuing to reject other distinct sibling IDs and cross-space siblings; add read-only preflight, an index-root creation lock for new-generation serialization, and existing-lock-only shared/exclusive acquisition before mutation.
- Modify `experiments/persistent_local_index/indexer.py`: require the concrete authentic session itself for v2 encoding; verify any approved base before `open_or_create_generation`; finalize immutable versioned receipt after source transactions.
- Modify `experiments/persistent_local_index/search.py`: select exactly the generation bound by an accepted attestation; hold shared lock across verification, SQLite/vector access and query completion.
- Modify `experiments/persistent_local_index/cli.py`: pass the authentic session (not a detached lambda/context pair), resolve exact candidate from the supplied attestation digest, and defer `_build_text_embedder` until trust verification succeeds.
- Tests: `test_siglip2_session.py`, `test_model_space.py`, `test_storage.py`, `test_indexer.py`, `test_search.py`, and `test_cli_e2e.py` as assigned below.

An independent read-only reviewer, who does not own source edits, reviews the exact final candidate and acceptance evidence. For a separately authorized authentic run, the reviewer may create the immutable review attestation after recomputing artifact hashes; it contains no subsequent Owner artifact-acceptance reference. The Owner first authorizes execution, then separately reviews the attestation and accepts the exact artifact digest. The Owner decides implementation readiness and any later remote/merge action.

## Task 1: Versioned identity and real-session provenance context

**Files:** `generation_provenance.py` (create), `siglip2_native.py`, `model_space.py`, `tests/test_siglip2_session.py`, `tests/test_model_space.py`.

**Interfaces:**

- `build_generation_spec(space, *, sampling_interval_seconds, schema_version=1, provenance_contract_version=None) -> GenerationSpec`; schema v1 uses the byte-for-byte existing ID formula, while v2 includes schema version 2 and provenance version 1 in `generation_id`. In both versions `space_id` remains derived only from `SemanticSpace`.
- The authentic CLI path returns the concrete loader-issued `AuthenticSiglip2Session` from `_build_image_embedder`; it carries a module-private capability created only after the checked loader returns. `index_inputs` requires that capability for v2, accepts that same object as the encoder, calls its own `embed_images`, and derives run/session fields from that object. A nominal session constructed by a caller or test, an independent `authentic=True` context, or an unrelated callable cannot authorize v2. This in-process capability is an accidental-misuse guard, not a cryptographic boundary. Synthetic/SigLIP1 callables retain their existing paths and cannot create authentic v2 receipts.
- `GenerationArtifactReceipt` is written with exclusive-create semantics to `provenance/receipts/<receipt-sha256>.json`. The filename is the SHA-256 of canonical receipt bytes and the record has no self-digest field. It records schema/provenance versions, monotonically increasing artifact revision, optional base receipt/accepted-attestation digests, generation and semantic/sampling identities, model/runtime and prior execution-authorization reference, committed geometry, and exact byte digests for manifest, finalized checkpointed SQLite and committed vectors. Execution authorization is checked by the controller as a run precondition; the recorded reference alone is not authority. The receipt is provisional and immutable.
- `GenerationReviewAttestation` is written with exclusive-create semantics to `provenance/attestations/<attestation-sha256>.json` by a separate read-only reviewer after independently recomputing hashes and reviewing runtime/source evidence. Its filename hashes canonical bytes without a self-digest field. It binds exactly one receipt digest, generation/revision, recomputed artifact digests, reviewer identity and finding; it contains no later Owner-acceptance reference. The Owner separately accepts by supplying the exact attestation SHA-256 to query or base resume. That expected digest is an out-of-band operational approval input, not a signature.

- [ ] Write tests showing schema-v2 authentic generation ID differs from authentic-looking v1 with identical `SemanticSpace` and sampling; assert semantic-space ID equality.
- [ ] Run `pytest experiments/persistent_local_index/tests/test_model_space.py -q` and `pytest experiments/persistent_local_index/tests/test_siglip2_session.py -q`; confirm the new tests fail for the missing version/context behavior.
- [ ] Add the smallest versioned dataclass/helper definitions and v1/v2 validation in the named files; preserve schema-v1 parse behavior.
- [ ] RED against pinned PR #291: create a v1 generation, then request a v2 with identical `SemanticSpace` and sampling; assert current `_reject_sibling_generation_with_other_space` raises `GENERATION_MISMATCH`. GREEN after repair: allow exactly that v1/v2 pair in separate generation-ID directories. Keep RED refusal for same-space v1/v1, v2/v2, a third sibling, or v1/v2 with different sampling (`GENERATION_MISMATCH`); cross-space siblings still raise `SEMANTIC_SPACE_MISMATCH`. Query never joins/selects by first same-space match.
- [ ] Test that the authentic path passes one loader-issued `AuthenticSiglip2Session` to `index_inputs` and invokes that same instance's `embed_images`; a nominally authentic constructed session, separate context, or unrelated/fake callable is refused before any v2 filesystem mutation. A test loader capability is test-only and cannot mint a production-valid receipt.
- [ ] Re-run the two focused suites; expected: new and prior tests pass, SigLIP1 v1 identity is unchanged. Confirm RED/GREEN without opening a model or treating synthetic output as authentic evidence.

## Task 2: Stable artifact finalization and write/resume gates

**Files:** `generation_provenance.py`, `storage.py`, `indexer.py`, `tests/test_storage.py`, `tests/test_indexer.py`.

**Interfaces:**

- `finalize_generation_receipt(paths, spec, session, *, revision, base_receipt_sha256=None) -> GenerationArtifactReceipt` runs after writer transactions close and SQLite WAL checkpoint/close under the exclusive lock; immutable receipt files are named by their content digest.
- `verify_generation_attestation(paths, expected_attestation_sha256) -> VerifiedGenerationAttestation` validates the exact content-addressed attestation, its receipt binding, generation/revision and current artifact bytes. Legacy exception use still requires contemporaneous independent exact-byte evidence; the 2026-11-14 receipt is insufficient.
- `index_inputs(input_path, index_root, spec, image_encoder, *, base_attestation_sha256=None)` preserves the existing positional inputs. For authentic v2, `image_encoder` must be the concrete loader-issued `AuthenticSiglip2Session` with its private loader capability; the function derives provenance from and invokes that same object. After controller authorization/session validation and read-only preflight, new-target creation acquires `<index_root>/generations/.creation.lock`, rechecks siblings and the exact generation ID under that lock, and branches on the recheck: if still absent, create the target and acquire its generation lock before releasing the root lock; if it appeared while waiting, acquire its existing generation lock without creating it and verify the accepted base attestation/current bytes before `open_or_create_generation` or any mutation. Existing targets follow the same no-create exclusive-lock and verify-before-open path. Retain the generation lock through finalization. Thus concurrent first creators serialize, same-target waiters cannot mutate unapproved state, cross-space rechecking is race-safe, and only the specified same-space/same-sampling v1/v2 pair is allowed.
- Query becomes `query_generation(index_root, live_space, texts, text_embedder_factory, *, expected_attestation_sha256, top_k)`. It selects the single exact generation ID bound to that attestation, acquires an existing lock shared without creating it, validates attestation/receipt/manifest/database/vector bytes, and only then calls `text_embedder_factory()`. The shared lock remains held through model-backed query embedding, SQLite metadata fetches, vector memmap scoring and result completion; `finally` closes SQLite/memmap handles before unlocking. Missing lock refuses without creation.

- [ ] Add temporary-index tests for stable manifest/SQLite/vector digests, reviewer-attestation binding and exact row/byte geometry.
- [ ] Add tests with WAL activity, stale WAL, vector tail, partial commit, altered artifact bytes, wrong generation ID and attestation digest; assert deterministic refusal and no writes on invalid base attestation.
- [ ] Add a storage/indexer RED that snapshots the index-root tree and proves missing/mismatched base attestation, fake encoder, missing existing lock, or changed artifact refuses before `open_or_create_generation`, SQLite write-open, mkdir, `touch`, or any byte change. The controller must not launch authentic execution without separately verified Owner execution authorization; a self-declared authorization ID is not treated as proof by code.
- [ ] Add two-process creation RED/GREEN tests. Different-ID contenders start from read-only preflight on an empty root; `<index_root>/generations/.creation.lock` serializes sibling recheck/create/transfer to the generation lock. The one same-space/same-sampling v1/v2 pair may finish in distinct intact directories; same-version or third siblings and a cross-space contender refuse without damage. For identical-ID contenders, the waiter rechecks the target after acquiring the root lock and takes the existing-generation path; without an Owner-accepted base attestation it refuses before `open_or_create_generation` and leaves the first creator's provisional files unchanged. Assert the code validates the loader-issued session before taking the root lock; the controller's separate execution-grant check is an external run precondition, not a self-declared code token.
- [ ] Add lifecycle tests: initial finalize creates one immutable receipt; receipt/attestation files cannot be replaced; append requires the current accepted attestation and creates revision N+1 with a new receipt; previous records remain byte-identical but do not authorize changed files; reapproval creates a new immutable attestation; interrupted append preserves state and refuses query/resume without mutation; retry requires Owner disposition and a fresh explicit root.
- [ ] Add lock tests with two processes/independent file handles: query shared lock blocks append's exclusive lock from before trust hashing through final query close; append lock blocks a query until finalization; readers never observe SQLite/vector bytes from different revisions.
- [ ] Run focused storage/indexer tests and capture the expected RED cases.
- [ ] Implement v2 write gates, checkpoint/close SQLite before hashing, require no WAL ambiguity, and bind only committed vector bytes; keep v1 SigLIP1 behavior on existing path.
- [ ] Require the Owner-accepted `base_attestation_sha256` and exact byte verification while holding the existing exclusive lock before `open_or_create_generation` or any write-side mutation. Refuse unverified partial state without changing it; document fresh `--index-root` as the retry path.
- [ ] Ensure interrupted unverified v2 state is preserved and cannot resume. Report `UNVERIFIED_GENERATION_FOR_RESUME`; a retry uses a fresh explicit index root.
- [ ] Re-run focused storage/indexer suites; expected: v2 receipt hashes verify after close, invalid/stale state refuses without altering files, existing v1 tests pass.

## Task 3: Query selection and pre-model trust verification

**Files:** `cli.py`, `search.py`, `storage.py`, `tests/test_search.py`, `tests/test_cli_e2e.py`.

**Interfaces:**

- Add `--generation-attestation-sha256` for authentic SigLIP2 query and base resume. The expected value is the Owner's separate artifact-acceptance decision over the review attestation, which binds the provisional receipt and exact artifact bytes. Reject absence/invalid form before `_build_text_embedder` or any mutation.
- Replace `_cmd_query`'s first-same-space candidate selection and eager text-model construction. Resolve only the exact generation ID named by the supplied digest-bound attestation; zero/multiple matches refuse. Keep different generation IDs physically separate: same-space v1/v2 siblings may coexist, but no vectors or rows are mixed; any sibling whose `SemanticSpace` fields differ continues to fail closed. SigLIP1 selection and behavior remain unchanged.
- Make query acquire its shared lock and verify attestation/receipt/artifacts before calling the deferred text-embedder factory. The lock covers every SQLite read and vector memmap use until query results are complete and resources are closed.
- Legacy exception is read-only and requires an externally reviewed attestation binding exact current manifest, SQLite and vectors. Never infer it from generation ID, row count, file size or old manifest fields.

- [ ] Add fake legacy v1 fixture with authentic-looking identity; assert authentic query rejects before text-embedder factory call.
- [ ] Use a test-only, nonserializable verifier decision sentinel that production verification cannot accept to exercise the post-verification v2 selection success path; missing, copied, malformed, stale or hash-mismatched synthetic attestations passed to the production verifier refuse before model factory call. No synthetic fixture can be production-valid.
- [ ] Add coexistence case containing legacy v1 plus new v2 of the same `SemanticSpace`; assert only receipt-bound v2 can be selected.
- [ ] Add a deferred text-embedder factory spy; absent, wrong, stale, copied, malformed, ambiguous or artifact-mismatched attestation must refuse before the factory is called and before any filesystem mutation.
- [ ] Production verification tests accept no attestation generated from synthetic encoder output.
- [ ] Add historical `83d78495…` receipt-shaped fixture without artifact hashes; assert refusal, with all fixture bytes unchanged.
- [ ] Run focused search/CLI tests and capture RED.
- [ ] Implement read-side verification before embedder construction, preserving existing SigLIP1 and synthetic query paths.
- [ ] Refuse legacy v1 authentic-looking generations by default. Permit only a separate exact-byte legacy receipt whose contemporaneous evidence binds the same historical artifact; never promote the 2026-11-14 size/ID-only receipt.
- [ ] Re-run focused suites; expected: all trust refusals occur before text-model construction, the test-only decision sentinel exercises the allowed control-flow branch, and SigLIP1 behavior remains unchanged. Do not call a synthetic fixture a verified authentic v2 generation.

## Task 4: Regression, adversarial coverage and independent review

**Files:** only the named test files above; add no additional source file unless a reproducible defect requires a separate Owner decision.

- [ ] Run all `experiments/persistent_local_index/tests/` suites using the already-installed compatible environment; no package installation.
- [ ] Confirm exact branch/base, diff inventory and no unrelated tracked/untracked changes; preserve `.trail/.gitignore`.
- [ ] Have an independent read-only reviewer audit the exact source SHA, test outputs, provisional-receipt/reviewer-attestation ordering, fake refusal, legacy compatibility and crash behavior. Reviewer must independently recompute artifact hashes for any later authorized authentic generation and explicitly distinguish operational assurance from cryptographic attestation and malicious-host exclusions.
- [ ] Stop before commit/push/merge. Return exact base SHA, uncommitted `HEAD` SHA, candidate tree hash, `git diff --binary` SHA-256, two-part changed-file inventory, test outputs, independent review memo and unresolved failures. Do not create a commit; the candidate is the verified uncommitted diff/tree, not a committed candidate SHA.

## Acceptance criteria

- New authentic SigLIP2 schema-v2 IDs differ deterministically from ambiguous v1 IDs without changing `SemanticSpace` fields or SigLIP1 identity.
- Fake/injected runtime cannot produce a v2 authentic provenance context.
- Writes, resume/append and queries enforce their respective gates before mutation or model construction.
- Only one v1/v2 sibling pair with identical semantic-space and sampling identity may coexist in physically separate directories; all other distinct siblings remain refused, cross-space siblings fail closed, and SigLIP1 behavior is unchanged.
- The exact checked authentic session is both v2 image encoder and provenance source; no separate context can bless unrelated synthetic output.
- Existing-generation trust checks run before `open_or_create_generation` or any v2 write mutation. Queries hold a shared lock across attestation verification, SQLite/vector reads and query completion; writers hold the exclusive lock across base verification and finalization.
- Competing fresh creators serialize through the index-root lock, recheck sibling manifests under that lock, acquire the new generation lock before releasing the root lock, and retain same-space-only coexistence/cross-space refusal.
- Receipt/attestation records are immutable and versioned; append/reapproval binds new bytes, interrupted writes remain preserved and refused, and Owner execution authorization is distinct from subsequent artifact acceptance.
- Tests can simulate an approval decision only through a test-only seam that production verification cannot accept; synthetic fixtures never issue production-valid authentic attestations.
- Receipt binds finalized manifest, checkpointed SQLite state and exact committed vector payload; no circular hashes, leftover WAL ambiguity or uncommitted tail is accepted.
- Current query recomputes hashes and requires the Owner-supplied expected reviewer-attestation digest.
- Legacy generation reuse requires independent exact-byte evidence; the historical receipt alone is refused for current reuse but remains unchanged as historical acceptance evidence.
- Missing/corrupt/ambiguous/interrupted state fails closed and remains on disk.
- All focused and broader index tests pass; independent reviewer reports no blocker.
- No cryptographic-authenticity claim, model inference, media access, Gate promotion, merge, push or implementation beyond separately authorized files/scope.
