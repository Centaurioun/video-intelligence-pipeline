# VIP-07 WP-NT5-P3 — Video Reference Consumption Architecture

**Date:** 2026-12-07
**Task:** `VIP07-WP-NT5-P3-DESIGN-102B`
**Governing decisions:** Principal Architect Rulings 103–105; Ruling 103 selected Alternative C with Alternative B's private shared-scoring principle.
**Branch/base:** `codex/vip07-102b-p3-design` at `793a4230200e22fb747782174044974b319f515c` (tree `ef0b706d6cf115f5519b31d1bfc469b645fac28a`).
**Status/scope:** Architecture design only. Ruling 106A authorizes this document's design-only commit and publication. No implementation plan, code, tests, configuration, model/provider/archive activity, or production use is authorized.

## 1. Decision

Implement `VIDEO_REFERENCE → VIDEO_WINDOW` as a startup-bound video reference serving capability (Alternative C). The capability owns the configured reference registry, expected registry commitment, checked query runtime, target video index identity, and persisted admission trust. It coordinates one coherent operation from request validation through admitted reference consumption and candidate ranking. It does not let a caller provide paths, trust commitments, query vectors, runtime identity, or an admitted-reference object.

Inside that capability, text and reference queries use one private exact scoring and ordering core (Alternative B's shared-scoring principle). The text route supplies its checked text embedding; the reference route supplies the validated singleton embedding returned by `prepare_and_consume_reference_query`. The shared core receives only a finite, float32, unit-normalized vector already proven compatible with the admitted VIDEO_WINDOW snapshot. It does not become a public `query_by_vector` API or a detached authorization boundary.

The target remains representation matched: the video reference is encoded by the checked VIDEO_WINDOW encoder and compared only with persisted VIDEO_WINDOW vectors from the same compatible profile and video space. No cross-representation fallback, query text substitution, RRF, or learned/pose reranker is part of this design.

## 2. Source-grounded current state

- `reference_admission.py` provides immutable admitted video frames, registry snapshot verification, bounded no-follow reads, source and manifest commitments, and `prepare_and_consume_reference_query`. For video it decodes the admitted bytes, verifies decoded-frame digests, constructs one ordered video window, calls the checked video encoder once, and requires a `preflight` `ProcessorReceipt`.
- `video_retrieval.rank_admitted_video_windows` currently accepts text and calls `runtime.embed_texts`; it then validates the admitted persisted snapshot/profile and exactly ranks stored vectors. `video_serving.search_admitted_video` is the current shared serving/projection boundary. Its results carry candidate identity, occurrence bindings, frame evidence, policy, persisted processor receipt, and native PTS/timebase fields.
- `read_admitted_video_revision` is already an application-level capture/verify mechanism for this storage format. Under the revision's shared lock it captures the sealed manifest, database, vector file, and receipt payloads; verifies admission/seal commitments and database/vector integrity; reads candidate metadata and records through the captured database descriptor; slices each vector's bytes from the separately captured `vectors` payload; checks captured payloads remained unchanged; then returns immutable records/vector bytes and releases the lock. This supports scoring the verified in-memory snapshot after the read returns. It is not an atomic filesystem snapshot. The P3 design preserves this mechanism rather than copying P2's POINT generation-plus-metadata lock transaction.
- `AdmissionTrustExpectation` and the persisted video admission receipt are distinct from the query encoder's `ProcessorReceipt`. The first authorizes the target persisted candidate revision; the second describes frame retention for this query's encoding preflight. They must never be substituted for one another.
- Current CLI, MCP, and Bridge video search surfaces accept text and route through shared video search. Existing `search_by_image` demonstrates a server-owned reference handler pattern; no VIDEO_REFERENCE route is active in those surfaces.

## 3. D103-P3 Design Obligations

Rulings 103–105 select the architecture and require these ten obligations to be explicit. The requirement identifiers below are binding references; their concise labels make the design response auditable.

| Requirement | Design response |
|---|---|
| **D103-P3-01 — Startup-owned authority** | A typed startup-bound video reference context owns the immutable registry, independently expected registry digest, `allow_video_reference` decision, checked runtime profile, required canonical `VideoBuildSpec`, target build identity, index root, generation/revision, and expected persisted admission receipt digest. It keeps `profile_id`, `runtime_identity`, profile fingerprint, and P1's `expected_runtime_implementation_id` as distinct values with separately checked meanings (see §4). Public input contains only opaque `reference_id` and `top_k` within the service's shared `1..100` bound. No client field can enable the modality or replace a trust value. |
| **D103-P3-02 — Ordered trust boundary** | Validate request shape, capability enablement, reference registration/modality, and top-K before media reads. Validate startup target/profile consistency, then read and authenticate the admitted persisted VIDEO_WINDOW snapshot using its existing reader before invoking query media decoding/encoding. Only after persisted trust and profile checks succeed does the composed P1 operation verify the registry snapshot, resolve/admit the exact registered reference, validate frame digests and native PTS manifest, and invoke the checked video encoder. Validate the returned embedding and query receipt before ranking. Every refusal is path-free at public interfaces. |
| **D103-P3-03 — Snapshot consistency and concurrent-writer analysis** | Treat `read_admitted_video_revision` as an application-level capture/verify boundary under the revision's shared lock, which coordinates with cooperative writers. It returns immutable captured candidate records and vector bytes after sealed-payload authentication, integrity checks, and unchanged-file-signature checks. Query encoding and scoring may run after lock release against those captured bytes. This is not an atomic filesystem snapshot: non-cooperative mutation can race the multi-file capture, and the current signature/digest checks detect covered changes but do not claim to prevent every hostile race or filesystem-level cross-file atomicity. A later ordinary writer cannot mutate the returned in-memory bytes; a pre-capture change must be represented by the trusted sealed/admitted receipt or refused by verification. Do not copy P2's POINT creation-lock/metadata-snapshot transaction. Preserve the reader's existing lock, descriptor, mutation-detection, and error-release behavior; if a concrete implementation needs stronger guarantees, return to architecture adjudication rather than claiming them here. |
| **D103-P3-04 — Singleton video encoding with verified ordered-frame and processor-receipt commitments** | Consume only immutable admitted frame bytes returned by P1; never reopen original registered paths after admission. Recompute decoded RGB digests, preserve ordered frame IDs and native PTS, construct exactly one `OrderedVideoWindow`, and invoke `CheckedSyntheticEG2Runtime` exactly once for initial qualification. P1 validates the encoder's original singleton float32 array, dimension, finiteness, and normalization before returning an immutable `tuple[float, ...]`; the tuple itself has no float32 dtype. Require the matching query `ProcessorReceipt` with `evidence_scope="preflight"`; this is processing/retention evidence, not proof of model forward consumption. |
| **D103-P3-05 — Strict finite normalized representation-matched embedding validation** | Establish persisted generation/revision, VIDEO_WINDOW representation, video-space/profile, model, processor, encoder contract, dimension, dtype, normalization tolerance, and construction/sampling/preprocessing/stream/time policies against the checked startup profile and target. Reconstruct a private float32 scoring vector from P1's validated tuple, then independently validate dimension, finiteness, nonzero norm, and normalization using the matched profile's tolerance. Record the validated source encoding representation and P1 receipt/provenance; do not claim the returned tuple carries a dtype. Apply equivalent persisted-vector checks before scoring. Reject any cross-representation or profile mismatch. |
| **D103-P3-06 — Private shared deterministic exact scoring** | Factor the internal score-and-order operation in `video_retrieval.py` so existing text retrieval and the new reference route use the same float64-accumulated inner product over validated float32 vectors, deterministic ordering by descending score then expected ordinal then vector row ID, and identical top-K semantics. Keep this helper private and accept only a validated vector plus one already captured authenticated immutable snapshot; do not expose arbitrary vectors, reopen persisted state, or duplicate arithmetic. Pure dense only: `dense_score` is present and `rrf_score` is `null`. |
| **D103-P3-07 — Separate query preflight receipt vs persisted candidate processor receipt** | Keep the persisted revision's admission/seal receipts, each persisted candidate window's processor receipt, and the current query's preflight `ProcessorReceipt` as three distinct evidence records. The persisted admission receipt authorizes the candidate revision; a candidate processor receipt describes its indexed window; the query preflight receipt describes retention of the admitted query frames. None substitutes for another, and `preflight` does not prove model-forward consumption. |
| **D103-P3-08 — Complete candidate identity/occurrence and rational native-PTS interval** | Each result remains a persisted candidate window, not the query window. Preserve candidate generation/revision, vector row ID, expected ordinal, window fingerprint, source SHA, occurrence bindings (occurrence ID and source revision), stream index, start PTS, end-exclusive PTS, rational timebase numerator/denominator, frames, policy, and persisted processor receipt. Keep query `source_revision_id`, source SHA, ordered frame digests/PTS, and manifest digest in separate query provenance. PTS are source-native integer ticks in their declared timebase; never convert a coarse query interval into native PTS or fabricate sub-second precision. Absent/ambiguous candidate occurrence binding cannot be represented as verified attribution. |
| **D103-P3-09 — Dense-only provenance, no fabricated text/RRF** | The public result sets `original_query=null` and carries opaque `reference_id` only in a dedicated path-free query-provenance object. Internally record `query_modality="VIDEO_REFERENCE"`, opaque `query_reference_id`, reference media digest, source revision, registry snapshot digest, video reference manifest digest, ordered frame digests/PTS, target generation/revision/video-space/profile, validated float32 source-encoding representation, query preflight receipt identity/scope, rank, `dense_score`, and `rrf_score=null`. Do not synthesize query text. Store candidate identity separately. Feed candidates into existing WP-NT-3 session-bound inspection and provenance; stateless requests without retained session history report `NOT_OBSERVED` provenance rather than fabricate it. |
| **D103-P3-10 — Existing text behavior and provisional/admitted separation** | Preserve MCP/Bridge text `search_video` and CLI `query-video` behavior, result ordering, error projection, and response fields. Initial P3 qualification uses `CheckedSyntheticEG2Runtime` exclusively; do not use `CheckedRealEG2Runtime` or a REAL_EG2 candidate-serving route. Ordinary admitted synthetic snapshots use `read_admitted_video_revision`; provisional qualification remains separate and cannot become an ordinary target by flag or receipt substitution. Do not enable IMAGE_REFERENCE→VIDEO_WINDOW or VIDEO_REFERENCE→POINT here. |

Product routes and public failure behavior are additional design requirements in §§9–10; they are not a D103-P3 obligation identifier.

## 4. Proposed Serving Composition and State Flow

The architecture boundary is one startup-bound `VideoReferenceServingContext`, orchestrated by `video_serving.py`, and one service operation `search_by_video_reference(reference_id, top_k)`. The private exact scorer is in `video_retrieval.py`; it accepts the already authenticated immutable snapshot and never reopens persisted state. This section settles service ownership and transport names without authorizing implementation.

1. A `ServerReferenceRegistry` and its separately configured expected snapshot digest.
2. A startup capability decision for VIDEO_REFERENCE and one `CheckedSyntheticEG2Runtime`, exclusively for initial P3 qualification. The context stores separately the profile's `profile_id`, `runtime_identity`, and `profile_fingerprint`.
3. A required, non-null canonical `VideoBuildSpec`, its recomputed video identity, and exact target generation/revision/video-space identity. P3 must reject omission even though P1 currently performs derived-identity validation only when a spec is supplied.
4. An index root and the exact persisted admission receipt digest/mode expected for ordinary serving.
5. A retained session history for provenance when the selected transport/session supports one.

**Identity mapping at the P1 boundary (F106-01):** the P3 startup context binds all identity fields directly from the configured checked synthetic profile and target snapshot. In the current P1 VIDEO_REFERENCE branch, `TrustedServerStartupContext.expected_runtime_implementation_id` is compared to `runtime.profile.profile_id` despite its name. P3 therefore supplies the separately recorded `profile_id` in that P1 field to satisfy the existing check; it does not treat that value as the runtime implementation identity. P3 separately requires `PreparedReferenceEmbeddingResult.runtime_implementation_id == runtime.profile.runtime_identity`, `profile_fingerprint == runtime.profile.profile_fingerprint`, and target `space_id`/generation/revision equal the recomputed `VideoBuildSpec` identity. The persisted video schema's `snapshot.runtime_identity` is matched to `profile_fingerprint` by the existing retrieval contract. No one field is coerced into another, and a mismatch at any mapping edge refuses the request.

Request processing is:

1. Parse only reference ID and top-K; validate type/range and confirm the startup capability is enabled. Resolve the registered entry and require VIDEO_REFERENCE. Check expiry only if the registry contract exposes an expiration state or field. Do not accept caller paths, expected digests, modality flags, generation IDs, revision IDs, runtime/profile values, arbitrary metadata filters, or an embedding.
2. Require the context's non-null canonical `VideoBuildSpec`; bind it to the checked synthetic runtime, recompute its `VideoIdentity`, and verify target generation, revision, and video-space before calling P1. Resolve only the ordinary admitted trust expectation for this exact generation/revision. Provisional qualification state is not a fallback.
3. Call `read_admitted_video_revision` once. It authenticates and captures the target candidate snapshot using the current video persistence contract. Reconcile the returned identity/profile/policy to startup identity before reference admission/encoding. No valid snapshot means no query encoder invocation. Retain the returned immutable snapshot for the complete ranking operation; no later persistence open, reload, or path-based lookup is permitted.
4. Construct an activated VIDEO_REFERENCE request internally. Call `prepare_and_consume_reference_query` exactly once with the context-owned registry, expected registry snapshot commitment, startup context, and `CheckedSyntheticEG2Runtime`. P1 verifies the original encoder result as a finite, normalized, dimension-correct float32 singleton before returning its immutable `tuple[float, ...]`, plus query preflight receipt and source provenance.
5. Reconcile all P1 result fields to the startup profile and target: the P1 compatibility field is checked as `profile_id`; `runtime_implementation_id` as `runtime_identity`; `profile_fingerprint` as the profile fingerprint; and space/generation/revision as the canonical video identity. Verify registry/media/manifest/frame commitments and receipt binding. Reject any mismatch before scoring.
6. Reconstruct a private float32 scoring array from P1's validated tuple. Independently check dimension, finiteness, nonzero norm, and profile-specific normalization tolerance, and retain internal provenance that the source was P1's validated singleton float32 encoder output. Pass only that checked array and the already captured immutable snapshot to the private exact scorer in `video_retrieval.py`. It scores only the captured snapshot and does no persistence access.
7. Record reference identity and ranked candidate identities in trusted session history with dense-only score provenance. Return the path-free public response defined in §9. Subsequent WP-NT3 inspection resolves only the returned candidate identities under the existing trusted index and disclosure context.

This order places target trust before reference encoder work, uses P1's server-owned composed consumption instead of treating a detached receipt as authority, and never ranks a separately reopened candidate snapshot.

## 5. Receipt and Evidence Semantics

Two receipt layers are required and intentionally independent:

| Receipt | Authority/evidence | Must not be confused with |
|---|---|---|
| **Persisted candidate admission receipt** | Startup-supplied expected digest is checked by the video persistence reader against the sealed candidate revision, generation, policy, records, and vectors. It establishes that this target candidate snapshot is an ordinary admitted revision. | Query encoder processing receipt, query media digest, or user-provided query metadata. |
| **Query `ProcessorReceipt`** | Returned by the checked query video encoder. It must identify the exact ordered query window/frame IDs and decoded input digests and satisfy the P1 contract. Under this design its required scope is `preflight`; it supports retention/preprocessing checks only. | Persisted candidate admission, model-forward evidence, or proof that candidates are relevant. |

Candidate records also contain persisted processor receipts that attest to indexed candidate-window processing. Those remain candidate-side receipts and are returned with their candidate rows. They are distinct from both the revision-level admission receipt and the current query's preflight receipt.

Search ranking is `MATCHED` in the retrieval-engine sense and `binding_eligible=false`, consistent with the current video result contract. It does not claim visual inspection or human relevance; WP-NT-3 may add `VISUALLY_OBSERVED` evidence from source-native candidate frames under its own disclosure contract.

## 6. Text Compatibility and Shared Scoring Boundary

The shared exact-scoring core accepts an immutable admitted snapshot, a profile-validated float32 unit query vector, and top-K. It performs no I/O, admission, model execution, vector normalization, text processing, fallback, or trust lookup. Callers are responsible for validating these inputs before crossing the private boundary.

The existing text flow continues to validate its text query, obtain the compatible persisted snapshot, encode using `embed_texts`, validate the singleton vector, then call the shared scorer. The reference flow obtains its vector through P1 instead. Both produce the same candidate ordering and dense score arithmetic for equal vectors and snapshots. Existing text result's `query` remains the original text; a reference result does not fabricate a text query and instead carries explicit reference query identity/provenance. Existing text response compatibility includes current errors, ordering, candidate projection and `query-video` CLI behavior.

This internal sharing avoids independent numeric implementations without making persisted vectors or user vectors a general-purpose external API. Cross-space checks occur before the scorer; score similarity alone is not evidence that two representation spaces are comparable.

## 7. Persistence Consistency and Concurrency Analysis

The video persistence read is the authority for a candidate snapshot. Its shared revision lock coordinates with cooperative writers. During that locked read, the implementation captures payloads by file descriptor, queries records/metadata from the captured database descriptor, slices vector bytes from the separately captured vector payload, validates seal/admission commitments and row/vector integrity, and checks file signatures before returning immutable records/vector bytes. This is an application-level capture/verify boundary, not an atomic filesystem snapshot. The checks detect covered changes; a non-cooperative actor may race separate file captures, and no claim is made that arbitrary hostile mutation is impossible. The scoring transaction ranks the exact records/vector bytes returned by that one read and does not require the shared lock during P1 query encoding.

The acceptance design must prove with the existing persistence contracts that:

- all payloads and expected metadata used by scoring came from one capture and one expected generation/revision/admission receipt;
- cooperative writer activity is serialized by the shared lock; covered concurrent file mutation is detected by the reader's capture/signature/integrity checks, without claiming atomic filesystem capture or universal resistance to non-cooperative races;
- mutation of source files after return cannot alter the immutable snapshot bytes already being scored;
- a changed/stale/corrupt receipt, seal, manifest, database, vector file, or row is refused before query encoding;
- all lock/file descriptors close on success and on read/validation exceptions; and
- a later ordinary writer/revision does not silently change the already captured trusted revision or its in-memory candidate/vector bytes.

Do not hold a long-lived shared lock over query model work by default: this would increase writer contention without changing the integrity properties of the captured immutable bytes. Do not introduce POINT-specific dual-lock ordering. If an implementation cannot show that the existing capture, digest, integrity, and signature checks adequately bind all ranking inputs under the documented cooperative-writer model, revisit the design rather than asserting atomicity or weakening the trust boundary.

## 8. Identity, Provenance, and Native Time

The query and candidate are separate entities:

- **Query identity:** registry reference ID, media SHA-256, source revision ID, source SHA-256, video manifest SHA-256, ordered decoded frame digests and PTS, rational timebase, stream index, and query processor receipt.
- **Target identity:** video generation ID, revision ID, VIDEO_WINDOW space ID, runtime/profile/policy identity, persisted admission/seal receipt commitments.
- **Candidate identity:** vector row ID and expected ordinal, window fingerprint, source SHA-256, candidate occurrence bindings and source revision IDs, stream index, half-open native PTS interval, rational timebase, persisted frames and candidate processor receipt.

Query PTS describe the reference source. Candidate PTS describe the target source. They are not comparable merely because both are integers. Keep each timebase attached to its own identity; retain `end_pts_exclusive` as half-open and never call a conversion to seconds frame-accurate. An absent or conflicting occurrence binding remains unresolved and must not be upgraded by query similarity.

## 9. Public Route Surface

`video_serving.py` owns the startup-bound `VideoReferenceServingContext`, orchestration, and public projection. `video_retrieval.py` owns only the private exact scorer described in §6. CLI/MCP/Bridge are adapters to the same service contract; none independently composes admission or ranking.

- **CLI:** Add `search-by-video`. Trusted startup configuration is loaded with no-follow/regular-file/size constraints. Caller input supplies an opaque reference ID and optional top-K only. Existing text `query-video` is unchanged.
- **MCP:** Add read-only `search_by_video`, registered only when trusted startup configuration enables the capability. Its schema has only `reference_id` and optional `top_k`. Do not overload text `search_video` or add an alias in this design.
- **Bridge:** Add `search_by_video` to the closed operation set and exact argument-field map. It uses the same handler and session history; no raw paths or trust commitments pass over JSON Lines.
- **Shared public contract:** `top_k` is an integer in `1..100`, default `10`, enforced at service level and by every adapter. The cap matches the existing MCP `_TOP_K` schema maximum and image-reference tool/Bridge validation maximum. Return `original_query: null`; put the opaque reference ID in dedicated path-free query provenance. Do not synthesize text or put paths, registry roots, digests used as trust secrets, or internal receipt material in public errors. Keep full identity and receipt reconciliation in trusted internal provenance/session history.
- **WP-NT-3:** Reuse the existing `inspect_visual_evidence` candidate-identity and session-history contract. A stateless CLI may return ranked candidates without retained visual-evidence session provenance; that state is `NOT_OBSERVED`.

## 10. Refusal and Failure Behavior

Failures are fail-closed and ordered before the earliest sensitive/expensive stage they invalidate:

| Failure family | Required behavior |
|---|---|
| Disabled capability, unknown ID, expired ID when expiry is represented by the registry contract, wrong modality, invalid top-K | Stable refusal before media read, candidate scoring, or query encoding. |
| Registry commitment mismatch, root/path escape, symlink/non-regular/oversized frame, changed compressed digest | Refuse before decoded media reaches the encoder; project only an allowlisted public code. |
| Invalid manifest, duplicate/empty frame IDs, bad/non-increasing/out-of-range PTS, invalid timebase, source/occurrence mismatch, duration/frame/aggregate budget violation | Refuse before encoder invocation. Do not resample or infer timestamps. |
| Missing/corrupt candidate receipt, invalid seal/manifest/database/vector snapshot, stale files, WAL/journal inconsistency | Refuse before P1 reference decode/encoder invocation. Return no partial/untrusted hits. |
| Provisional-only candidate receipt or qualification mode mismatch | Refuse ordinary search. No fallback or implicit promotion. |
| Runtime/profile/video space/policy/revision mismatch | Refuse before query encoding when startup identity suffices; otherwise before ranking. |
| Encoder exception, missing/wrong-scope query receipt, bad shape/dtype/nonfinite/zero/nonunit query vector | Return no candidates. Preserve internal diagnosis while projecting safe error code. |
| Invalid/non-unit persisted vector or score nonfinite | Treat the captured revision as invalid; return no partial result. |
| Ambiguous candidate occurrence attribution | Preserve row and its stored native time fields, but report occurrence attribution unresolved; never infer identity from a score. |
| Storage/serialization failure | No path disclosure, no partial hit response, stable unavailable/error response through each transport. |

All errors must preserve the invariant that an upstream trust refusal cannot invoke the query encoder or scorer; failures after the one authorized encoder call cannot leak partial ranked output.

## 11. Acceptance Obligations for a Future Authorized Implementation

This architecture is not a test plan, but a future implementation must demonstrate at least:

1. One valid admitted VIDEO_REFERENCE produces exactly one video-encoder call and one query preflight receipt, then ranks against the matching admitted VIDEO_WINDOW revision.
2. Target snapshot, persisted admission, registry snapshot, profile, space, or modality mismatch causes zero reference encoder calls and zero returned candidates.
3. Wrong registry digest, manifest commitment, changed file, invalid frame ordering/PTS/timebase, unsafe path, and resource-limit refusal occur before encoding.
4. Query output must be singleton finite float32, correct-dimension, normalized; its receipt must bind every admitted frame in order with `preflight` scope.
5. The text route and reference route use the same exact scorer; equal input vectors produce bit-for-bit equal scores and deterministic tie ordering without changing text's query field or public behavior.
6. Candidate snapshot mutation during capture is blocked or detected; mutation after capture cannot change scored rows/vectors; failures release lock and descriptors; query model work does not require P2-specific locks.
7. No provisional REAL_EG2 revision can enter ordinary reference search; no test-only bypass changes ordinary admission.
8. Candidate occurrence bindings and native PTS/timebases survive public projection exactly; query-source coordinates remain distinct.
9. Session history records opaque query identity, query digest/manifest/frame identity, modality, target identity, dense score, `rrf_score=null`, and candidate identity without fabricated query text; WP-NT-3 resolves the same candidates.
10. CLI, MCP, and Bridge invoke the shared capability with exact input allowlists, trusted startup configuration, path-free errors, and bounded outputs; the legacy text CLI/MCP/Bridge behavior remains compatible.

Synthetic/model-free tests can prove control flow, commitments, exact scoring, lock/capture semantics and projection. They cannot establish real EG2 retrieval usefulness, real model-forward observation, human relevance, archive-scale latency, or production authority.

## 12. Alternatives and Tradeoffs

| Alternative | Disposition | Reason |
|---|---|---|
| A — Standalone vector-query adapter with detached prepared receipt and public rank-by-vector method | Rejected for this selected design | It separates admission from target trust and exposes a reusable vector boundary that can be called without the startup-bound VIDEO_REFERENCE operation. A private scorer is retained only after service-owned checks. |
| B — Typed immutable admission receipt as the public P3 boundary | Rejected as the outer architecture; retained internally for shared scoring principle | The cross-call receipt boundary would need explicit origin, lifetime and target-binding semantics. P3's selected Alternative C can perform verification, P1 consumption and ranking in one server-owned serving capability while reusing the score core privately. |
| C — Combined startup-bound reference service | **Selected** | It ties registry, capability, runtime, target revision and persisted admission to one configured service. It centralizes refusal order and transport-independent response/provenance. Tradeoff: more startup context/lifecycle wiring and a broader service integration surface than a function-only adapter. |
| Copy P2 POINT lock transaction literally | Rejected | The video store already has revision-scoped locking, descriptor-bound capture, sealed payload validation, immutable snapshot construction and post-capture mutation checks. POINT's generation-plus-metadata snapshot transaction is a different storage contract. |
| Duplicate exact ranking for video references | Rejected | It risks score, tie-break, persisted-vector validation and response drift from text video search. |
| Cross-representation retrieval, RRF, learned reranker, implicit text fallback | Deferred | They require separate compatibility/evaluation decisions and are outside pure representation-matched dense P3. |

**Reconsideration triggers:** Reopen this architecture if the persisted reader cannot bind all scored records/vector bytes to the verified admitted revision under the stated cooperative-writer model; if a supported transport cannot preserve the shared path-free contract while retaining trusted provenance; if P1's identity mapping or immutable singleton output contract changes; or if Owner/Architect seeks real query runtime, cross-representation search, RRF, or reranking. Any such change needs its own decision and authority before implementation.

## 13. Dependencies and Unresolved Decisions

**Required existing dependencies:** P1's composed `prepare_and_consume_reference_query`; immutable `ServerReferenceRegistry` and expected snapshot digest; checked VIDEO_WINDOW runtime and canonical `VideoBuildSpec`; `AdmissionTrustExpectation`; `read_admitted_video_revision`; exact video result/projection contracts; shared MCP/tool/Bridge route patterns; WP-NT-3 candidate/session provenance.

**Upstream/downstream boundary:** P3 depends on accepted P1 consumption and a trusted admitted VIDEO_WINDOW revision. It does not implement P1 admission, P2 POINT retrieval, video persistence changes, or evaluation readiness. P4 is expected to adapt route surfaces after the shared P3 serving contract is adjudicated. P5/E2E qualification and P6 evaluation must remain separate work and grants.

**Resolved by Ruling 106:** orchestration is in `video_serving.py`; the private scorer is in `video_retrieval.py`; route names are CLI `search-by-video` and MCP/Bridge `search_by_video`; public `original_query` is always `null` with opaque identity in dedicated provenance; initial qualification uses `CheckedSyntheticEG2Runtime` exclusively. The `1..100`/default-10 top-K contract is shared at the service layer.

**Remaining implementation-time checks (not design alternatives):**

1. Verify concrete persisted receipt/seal checks bind every captured record and vector byte under the documented cooperative-writer model. If not, return for architecture adjudication before implementation proceeds.
2. Confirm transport-specific output projection preserves the common path-free public contract and trusted internal provenance without leaking receipt secrets.
3. A future request for real query runtime, cross-representation retrieval, RRF, learned reranking, or a different route contract requires a separate architecture decision and authority; it is not enabled by this design.

## 14. Six-Cycle Iterative Refinement

1. **C1 — Evidence inventory:** Read the current retrieval plan, P1 architecture/implementation handoff, reference admission/consumption, checked video runtime, video serving/retrieval, persistence lifecycle, and CLI/MCP/Bridge route patterns. Established P1 returns one consumed VIDEO_WINDOW embedding and query preflight receipt; current video ranking is text-only.
2. **C2 — Problem and authority boundary:** Identified the gap as connecting trusted VIDEO_REFERENCE consumption to one authenticated persisted VIDEO_WINDOW candidate snapshot without exposing caller-controlled vector ranking or confusing query receipt with candidate admission. Applied Ruling 103's Alternative C outer service and private shared scorer.
3. **C3 — Consistency and identity reconciliation:** Compared existing video and POINT mechanics. Chose video's own revision lock, sealed/admitted payload capture and immutable snapshot read; rejected mechanically copying P2's POINT multi-lock path. Kept query source, target revision, and candidate source/occurrence/timebase as distinct identities.
4. **C4 — Flow and failure ordering:** Put target receipt/profile/snapshot verification before P1 query media work; keep registry verification and immutable admission inside P1; require singleton checked encoding and validate the result before the private scorer. Defined no partial-hit behavior on any error.
5. **C5 — Adversarial review:** Covered registry/media tampering, unsafe paths, malformed native PTS/timebase, stale/corrupt target receipts, provisional qualification, runtime/space mismatch, lock-time mutation, post-capture mutation, invalid vectors/receipts, score ties, ambiguous occurrences, transport fields, and error leakage.
6. **C6 — Qualification and uncertainty boundary:** Defined synthetic/model-free acceptance obligations without claiming model-forward evidence or retrieval utility. Applied Ruling 106 to freeze service/scorer ownership, route names, `original_query=null`, shared top-K, and synthetic-only initial qualification. Kept concrete capture-binding sufficiency as an implementation-time verification obligation.

**Cross-lane review record:** An independent P6-lane adversarial document review of the earlier P3 design was reported as finding no blocking architecture defects. Its scope was read-only design review; it did not run code or tests, exercise runtime behavior, establish retrieval utility, or constitute final artifact acceptance/certification. Ruling 106 changes and this resulting revision were not covered by that earlier review. Separate final review/adjudication remains required.

**Disposition requested:** Architect review of this design only. No implementation plan or source change is implied.
