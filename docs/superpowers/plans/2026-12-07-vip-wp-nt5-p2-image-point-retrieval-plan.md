# VIP-07 WP-NT5-P2 — Image-to-POINT Retrieval Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Search an attested persisted POINT generation from one trusted admitted image reference and return deterministic, source-attributed dense results.

**Architecture:** Add one product-facing image-reference query operation to `PersistentLocalSemanticIndexEngine`. It owns one shared-lock transaction: verify schema-v2 generation attestation and independently committed POINT metadata snapshot, invoke accepted P1 consumption exactly once, validate the bound singleton embedding, rank through the existing exact-search core, and resolve candidate attribution from the verified metadata snapshot before releasing either lock.

**Tech Stack:** Python 3.14, NumPy float32, SQLite, immutable `vectors.f32`, existing `WriterLock`, P1 reference admission/consumption, generation provenance, POINT metadata snapshots.

**Spec:** `docs/superpowers/specs/2026-12-06-vip-wp-nt5-real-reference-retrieval-design.md`; binding P2 amendments: Principal Architect Ruling 091, Sections 3–5.

## Global Constraints

- P2 image retrieval requires generation schema 2 with provenance contract version 1.
- Verify both independently trusted generation-attestation and metadata-snapshot commitments before image reads or encoder calls.
- Preserve accepted P1 RGB-byte consumption; call `prepare_and_consume_reference_query` once per accepted image query.
- Acquire the existing shared creation lock before the existing shared generation writer lock; hold both through attestation, snapshot verification, P1 consumption, ranking and attribution.
- Do not recursively acquire either non-reentrant lock or reopen a different index snapshot between verification and ranking.
- Preserve exact-search arithmetic, active-row eligibility, metadata-filter coverage, guarded metadata fetch and deterministic tie-breaking.
- No fabricated text, lexical score, RRF score, cross-representation fallback or calibrated relevance probability.
- `top_k` must satisfy `type(top_k) is int and top_k > 0`; booleans are invalid.
- Preserve source-native PTS and rational timebase; an unknown or ambiguous occurrence/stream attribution is never `VERIFIED`.
- Keep reference identity/provenance separate from candidate-source identity.
- Preserve schema-v1 P1 compatibility; do not create a schema-v1 P2 execution fallback.
- Synthetic-only tests; no model load, model/download activity, real archive, provider call, dataset acquisition or Gate promotion.

## Review Focus

- Index or snapshot changes between validation and ranking: prove the two shared locks span the entire operation and are released on every exit.
- Missing, wrong, stale or internally inconsistent generation/metadata commitment: refuse before image file read and encoder invocation.
- Empty generation or no eligible rows: return an empty candidate tuple with explicit metadata coverage.
- Duplicate, missing or conflicting source-native attribution: do not promote it to verified occurrence/stream evidence.
- Tied scores, inactive rows and metadata filters: match current exact ranking and coverage semantics.

---

## Exact Interface Contract

Add the following method and result records in `src/vip_fvs/semantic_index.py`:

```python
@dataclass(frozen=True)
class ImagePointCandidate:
    rank: int
    similarity_score: float
    row_id: int
    candidate_source_sha256: str
    source_revision_id: str | None
    occurrence_id: str | None
    occurrence_identity_state: Literal["VERIFIED", "UNVERIFIED"]
    stream_index: int | None
    stream_attribution_state: Literal["VERIFIED", "UNVERIFIED"]
    source_sample_pts: int
    source_timebase_num: int
    source_timebase_den: int
    provenance_ref: str | None

@dataclass(frozen=True)
class ImagePointSearchResult:
    reference_id: str
    reference_media_sha256: str
    reference_source_revision_id: str
    reference_provenance_ref: str
    target_representation: Literal["POINT"]
    target_generation_id: str
    semantic_space_id: str
    generation_attestation_sha256: str
    metadata_snapshot_sha256: str
    candidates: tuple[ImagePointCandidate, ...]
    metadata_filter_coverage: MetadataFilterCoverage | None

def query_image_reference(
    self,
    index_root: Path,
    spec: GenerationSpec,
    request: ActivatedReferenceQuery,
    *,
    registry: ServerReferenceRegistry,
    startup_context: TrustedServerStartupContext,
    runtime: CheckedRealEG2Runtime,
    expected_attestation_sha256: str,
    metadata_snapshot: PointMetadataSnapshot,
    expected_metadata_snapshot_sha256: str,
    expected_metadata_scope: LexicalScope,
    expected_manifest_digest: str,
    top_k: int,
    metadata_filter: MetadataFilter | None = None,
) -> ImagePointSearchResult: ...
```

`expected_*` commitments and `expected_metadata_scope` are independent trusted inputs; never derive the expected values from a mutable/untrusted snapshot argument. Require `request.modality == IMAGE_REFERENCE`, target `POINT`, matching schema-v2 `GenerationSpec`, startup context, registry, runtime and all commitments. A genuinely empty generation may produce an empty result only after its generation attestation and metadata snapshot verify. A corrupt or stale generation must fail closed and must never be converted to a successful empty result. Invalid `top_k` raises `ValueError("INVALID_TOP_K")` before locks, media reads or encoding.

The independently trusted scope must match the effective target generation, POINT representation, semantic space and canonical `_runtime_identity(runtime)`. The reference result fields come from the verified registered reference entry and accepted P1 consumption. Candidate attribution joins each `LocatedSearchHit` to exactly one independently verified, `ACTIVE` `PointMetadataSnapshotRecord` by candidate source digest, PTS, rational timebase and selected stream. Zero, inactive, or multiple matches produce `UNVERIFIED` revision/occurrence attribution; they must never be inferred from the reference identity or from a candidate path alone. Preserve persisted source digest, PTS and rational timebase independently of snapshot attribution. A known persisted stream index may be returned as measured row evidence, but does not by itself establish verified occurrence attribution. Similarity values remain the canonical exact-search scores.

The accepted snapshot contract is currently single-revision: every record revision must equal `LexicalScope.revision_id`. This fixture and P2 slice do not qualify archive-wide or multi-revision attribution; such a capability requires a separately designed and authorized snapshot contract. The snapshot scope runtime identity follows the existing `_runtime_identity(runtime)` convention, including the profile fingerprint suffix where the runtime qualification mode requires it.

## Lock and Snapshot Contract

1. Validate argument types, strict positive `top_k`, modality and required non-empty commitments without touching reference media.
2. Resolve and validate the existing schema-v2 generation paths and regular lock files.
3. Acquire `WriterLock.existing_shared(index_root / "generations" / ".creation.lock")`, then `WriterLock.existing_shared(paths.lock)`.
4. Under both locks, verify expected attestation using an unlocked internal verifier over these already-locked paths; do not call a wrapper that reacquires locks.
5. Verify `PointMetadataSnapshot` with `verify_point_metadata_snapshot`, passing the independent expected digest, scope, manifest digest and attestation digest.
6. Invoke `prepare_and_consume_reference_query(request, registry=..., startup_context=..., runtime=...)` exactly once. Confirm the result binds the same generation, POINT representation, semantic space, runtime/profile and registry commitment.
7. Reuse the existing single-snapshot located-query loader and exact ranking arithmetic with the validated float32 vector; do not pass through text embedding or public `query_by_vector()` that can open another snapshot.
8. Resolve attribution against the already verified snapshot records, construct the immutable result, then release generation and creation locks in reverse order on success or exception.

For the single-snapshot code path, factor internal locked helpers from `generation_provenance.py` and `search.py` as needed. Existing public text-query and similarity-query signatures/results remain backward compatible. Schema-v1 paths and standalone precomputed embeddings cannot invoke this image-reference method.

## Files and Ownership

### Task 091A — Test-only checkpoint (completed before production authorization)

- Create `tests/vip_fvs/unit/test_image_reference_retrieval.py` with the persisted fixture and acceptance nodes below.
- Create this plan.
- Append a dated Ruling 091 reconciliation pointer to `docs/superpowers/plans/2026-12-06-vip-wp-nt5-reference-retrieval-plan.md`.
- Create compact append-only execution state under `docs/agent-runs/2026-12-07-wp-nt5-p2-point-acceptance-checkpoint/`.
- **Zero production-source changes.**

### Task 091B — Production implementation (not authorized by Ruling 091)

- Modify `src/vip_fvs/semantic_index.py`: result records and `query_image_reference` boundary.
- Modify `experiments/persistent_local_index/search.py`: unlocked single-snapshot vector ranking helper, preserving existing exact arithmetic and guarded metadata access.
- Modify `experiments/persistent_local_index/generation_provenance.py`: locked verifier core plus existing public lock-owning wrapper, only if necessary to avoid nested shared-lock acquisition.
- Modify `src/vip_fvs/point_metadata_snapshot.py` only if the current immutable snapshot validator cannot express the required independent expected scope/digests; preserve existing API behavior.
- Modify only strictly necessary task-local fixture code in the authorized new test module; do not edit the frozen P1 test source.

## Task 091B Acceptance Nodes

The authorized test module must contain compact fixtures and nodes mapped to Architect requirements:

| Requirement | Test node | Required evidence |
|---|---|---|
| AC91-01, AC91-08 | `test_ac91_01_attested_image_reference_returns_exact_dense_point_hits` | Actual schema-v2 SQLite/vector fixture and explicit actual generation-attestation verification; one accepted P1 RGB image consumption; float32 exact-score expectations, reference revision/provenance, distinct candidate identity, PTS/timebase/stream, and no query-text/lexical/RRF result fields. |
| AC91-02 | `test_ac91_02_attestation_refusal_precedes_reference_media_read_and_encoding` and `test_ac91_02_existing_attestation_rejects_stale_persisted_artifact_before_reference_read` | Missing/unknown digests and an existing valid attestation made stale by a vector artifact mutation; integrity-specific refusal before actual P1 `_read_from_bound_root` or encoder. |
| AC91-03 | `test_ac91_03_wrong_target_or_snapshot_commitment_fails_closed` and `test_ac91_03_self_consistent_snapshot_for_incompatible_target_scope_is_refused` | Wrong generation, space, runtime/profile, registry and snapshot commitments, plus self-consistent snapshots with incompatible generation, representation, semantic-space, or runtime scope. |
| AC91-04, AC91-09 | `test_ac91_04_shared_locks_cover_consumption_ranking_and_exception_release` | Instrument actual `_shared` and `_fd` state; assert both locks around receipt/metadata verification, P1 media read and encoder, exact ranker and candidate construction; reverse-order release after success, encoder failure and post-ranking failure. |
| AC91-05, AC91-06 | `test_ac91_05_exact_ties_inactive_rows_filters_and_positive_top_k`, `test_ac91_zero_eligible_rows_returns_empty_with_complete_filter_coverage`, and `test_ac91_06_unknown_filtered_metadata_reports_partial_coverage` | Active/inactive rows are fixed before receipt creation; deterministic tied top-K boundary, strict positive `top_k`, and COMPLETE/PARTIAL filter coverage. |
| AC91-07 | `test_ac91_07_ambiguous_snapshot_attribution_is_not_verified` and `test_ac91_07_ineligible_snapshot_attribution_preserves_persisted_row_evidence` | Active unique records verify attribution; missing, inactive, or conflicting records leave revision/occurrence unverified while preserving canonical persisted SHA, PTS, timebase and measured stream fields. |
| AC91-09 | `test_ac91_09_invalid_encoder_result_cannot_return_hits` | Wrong batch, dimension, dtype, non-finite and unnormalized outputs fail only after exactly one real synthetic encoder invocation and cannot return a result. AC91-04 instruments resource release. |
| AC91-10 | `test_ac91_10_existing_text_and_similarity_interfaces_remain_compatible` | Existing text and similarity APIs retain output contracts using the same valid fixture. |

Additional node `test_ac91_valid_empty_generation_returns_no_candidates` covers a valid empty attested generation; stale/corrupt generation refusal is separate under AC91-02. `test_ac91_schema_v1_never_uses_an_unattested_image_query_fallback` covers schema-v1 refusal. The 092A evidence records fixture verifier confirmation independently of the deliberately absent P2 interface.

## Executable Steps for Task 091B

1. Run the test-only checkpoint from its recorded base and record `INTERFACE_RED`, `BEHAVIOR_RED`, `BASELINE_GREEN`, `PREREQUISITE_RED` or `BLOCKED` per node. An absent method is `INTERFACE_RED`, never claimed as a reproduced behavior defect.
2. After Architect authorizes 091B, factor locked helpers only where needed and implement the method minimally against these frozen tests.
3. Run the exact acceptance nodes, relevant existing exact-search and text/similarity regressions, frozen P1 test module, 153-node P1/runtime regression, 194-node P6 compatibility inventory, and workspace verifier. Preserve unrelated pre-existing untracked `.build/`.
4. Secret-audit the staged candidate and full commit range; inspect exact changed paths and prove the frozen P1 test blob remains `67c1666a4482b6d0e5e5639141576922e96f11c2`.
5. Create a signed immutable successor of the then-current accepted engineering HEAD; publish only by ordinary fast-forward-safe, non-force update to the existing engineering branch after task authorization.

## Six-Cycle Reconciliation for Ruling 091

1. **Current evidence:** accepted base `571d3a3f4ff22cee142b4d603696af9c118d016b`; P1 has one composed admission-to-consumption operation; search already has canonical exact ranking, active-row filtering, guarded metadata fetch, and attestation-aware locking.
2. **Assumptions/root cause:** a precomputed `query_by_vector()` allows encoding before index attestation and may rank a later reopened generation. That cannot satisfy the P2 image-reference trust order.
3. **Contract/dependency reconciliation:** schema-v2 generation attestation, independent metadata snapshot digest/scope, registry commitment, checked P1 runtime, exact persisted vectors and native POINT attribution are mandatory inputs to one transaction.
4. **Acceptance design:** use actual schema-v2 SQLite/vector files and valid synthetic generation attestations; maintain independent vectors, media-read/encoder/lock instrumentation, and map AC91-01..10 to named compact nodes.
5. **Adversarial review:** include stale/wrong commitments, pre-read refusal ordering, tied scores, inactive/unknown rows, invalid outputs, empty/no-eligible generations, and ambiguous attribution; keep test setup failures distinct from feature red.
6. **Scope/evidence reconciliation:** Task 091A writes tests/planning/evidence only. Task 091B is a separate Architect authorization boundary. P1 frozen source, VIDEO_WINDOW, P6, CLI/MCP/Bridge, model execution and protected media remain untouched.

## Six-Cycle Reconciliation for Ruling 092 — Test Amendment

1. **Observed review evidence:** the first test-only candidate was durably published, but its inactive-row mutation happened after receipt creation; several assertions did not prove protected critical-section coverage, actual stale-artifact detection, canonical metadata identity, or full provenance/filter/error contracts.
2. **Root causes:** fixture finalization occurred too early; unknown attestation IDs were mislabeled as stale artifacts; lock enter/exit counting did not observe shared mode, file descriptors, actual operation boundaries, reverse release or exceptions; snapshot scope compatibility and unknown metadata were under-specified.
3. **Contract reconciliation:** all intended valid row/metadata/attribution variants now precede receipt and attestation creation; each valid fixture calls the actual generation-attestation verifier. A separate artifact-corruption case retains the original trusted digest. Snapshot runtime identity uses `_runtime_identity(runtime)`, and target scope must match generation, POINT representation, space and runtime. The active snapshot is explicitly single-revision.
4. **Acceptance repair:** test nodes now assert exact float32 scores and tie-at-top-K order, active-row exclusion, complete/partial filter coverage, reference/candidate identity separation, native PTS/timebase/stream, no fabricated text or fusion scores, and actual encoder invocation. Lock instrumentation wraps real locks, verifier/ranker, P1 read and candidate construction without replacing them.
5. **Adversarial review:** normal completion, invalid encoder output, post-rank failure, missing/unknown/stale attestation, mismatched and internally consistent incompatible scope, missing/inactive/conflicting attribution, valid empty versus corrupt generation, and unknown metadata are distinguished.
6. **Scope/evidence reconciliation:** Ruling 092A permits one bounded test-only successor plus plan/ledger/evidence changes. Production source remains unchanged; the original 091A signed checkpoint is preserved. No other package, P1 remediation, archive, model/provider or main integration is included.

## Ruling 093A — Acceptance Amendment

Ruling 093A authorizes the following test and plan corrections on the scoped test-only lane:

1. `LexicalScope` rejects `VIDEO_WINDOW` during construction. Preserve this as a baseline scope-protection test; use constructible mismatched generation, semantic-space and runtime scopes for P2 target-scope rejection.
2. A PARTIAL metadata-coverage row has no canonical `source_objects` parent and cannot coexist with an attested schema-v2 generation under the required foreign-key/source-object integrity. Exercise the existing lower-level `_metadata_filter_mask` compatibility contract with one known and one unknown synthetic row. Separately mutate a fully attested fixture by removing its canonical source object, then require the existing attestation verifier to reject the corrupted database before any P2 result is possible. Do not create a supposedly valid attested fixture with missing source objects.
3. For AC91-04 instrumentation, wrap the shared `_exact_top_k_located_indexed` ranking primitive. Do not instrument `_query_generation_with_locations_locked`, which is the text-only orchestration path. Preserve assertions for actual shared locks through verification, P1 media read/encoding, ranking and attribution, and reverse-order release on success and errors.
4. Before these amendments are rerun, preserve the prior classification as **27 INTERFACE_RED, 2 PREREQUISITE_RED, 1 BASELINE_GREEN (30 total)**. On an amended run, report the observed outcomes and classifications from that run separately; absence of the P2 operation remains INTERFACE_RED.

Production source remains outside this correction. Ruling 093A limits changes to this plan, `tests/vip_fvs/unit/test_image_reference_retrieval.py`, and compact evidence in `docs/agent-runs/2026-12-07-wp-nt5-p2-acceptance-amendment-093a/`.

## Ruling 094A — Durable Regression Evidence Reconciliation

Principal Architect Ruling 094 accepted P2 at `fa8eb3dcbf14f9107fd603d3be541a4bd1410803` / tree `6f3565b2c2f328b420faa09cb79714e1dbc7fe44` as **QUALIFIED — SYNTHETIC / MODEL-FREE SCOPE** and activated P4-POINT. Rulings 094.1 and 094.2 required completion of the missing original regression inventories and correction of the evidence publication destination. This addendum records that event without modifying the historical 093A or initial 094A receipts.

- The P1/runtime 12-module inventory was freshly collected and executed against the exact accepted P2 candidate: **153 nodes, 153 passed, exit 0**.
- The P6 compatibility 8-module inventory was freshly collected and executed against the same candidate: **194 nodes, 194 passed, exit 0**.
- Complete commands, exact node manifests, per-file counts, outputs, exit records, candidate identity, environment, checksums and initial failed-attempt disclosures are preserved in [`2026-12-07-wp-nt5-p2-certification-reconciliation-094a`](../../agent-runs/2026-12-07-wp-nt5-p2-certification-reconciliation-094a/README.md), with the append-only [execution ledger](../../agent-runs/2026-12-07-wp-nt5-p2-certification-reconciliation-094a/execution_ledger.md).
- These newly reproduced 153/194 results remain distinct from the prior 159-node durable subset and the original full 464 executions, which remain Controller-reported because their original complete output was not retained. P2 acceptance is not reopened.
- The initial 094A successor was published to a sibling engineering branch. The established recovery engineering branch was subsequently advanced by an ordinary fast-forward to `87e9d1df757d5fdbaa680968157812759e650c5d`; the sibling branch is preserved at the same commit. Ruling 094.2 independently verified both refs. Canonical `main` remains `92788977033515770c58444592dbcc65fde31ae6`.
- No P2 production, frozen acceptance test, or historical ledger was changed by this evidence reconciliation. No Gate, model/provider, archive or real-media operation was performed.
