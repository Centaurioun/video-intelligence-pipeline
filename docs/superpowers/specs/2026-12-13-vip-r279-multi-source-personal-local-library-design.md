# R279 Multi-Source Personal Local Library Search Design

**Status:** `READY_FOR_MULTI_SOURCE_DESIGN_ADJUDICATION`
**Design base:** `221555b071fe7b04a08b867810f31d8125eded85`
**Authority:** documentation and read-only design only. No implementation, inference, source-media access, dependency change, production operation, Gate promotion or canonical-main integration is authorized.
**Decision owner:** Principal Architect

This design turns the accepted read-only preparation and the Architect-selected direction into a bounded Personal Local library-search contract. The integrated P1/S1/P2/P3 portfolio at R279 remains closed and accepted synthetic evidence. This document proposes a successor capability; it does not reinterpret or widen any accepted P1, S1, MCP, bridge, desktop, source-rights or BUILD authorization.

## 1. Goal and non-goals

Let the Owner search one explicitly selected, immutable local library snapshot using one natural-language query. Return a deterministic global top-k across already-built, compatible `VIDEO_WINDOW` representations while retaining each result's source occurrence, source revision, byte digest, stream, source-native PTS/timebase and evidence class.

The initial design supports one compatibility domain and one all-or-nothing library snapshot. It reuses unchanged eligible sealed artifacts when library membership changes. It does not federate incompatible generations, compare raw scores across model/profile spaces, create per-source runtimes, add a vector database, or perform media inference during search.

## 2. Evidence and the current execution chain

### 2.1 POINT / generic multi-source capabilities are separate

`src/vip_fvs/multi_source_index.py:index_multi_source_manifest` accepts a single `MultiSourceManifest`, index root and `SemanticSpace`, then invokes the existing point/image `index_source` operation for its entries. Per-entry failures are recorded and the manifest-to-generation binding is published only after all entries are accepted. This establishes useful persistence and immutable-membership patterns; it does not prove Personal Local `VIDEO_WINDOW` compatibility.

`src/vip_fvs/multi_source_retrieval.py:retrieve_multi_source` similarly accepts one generic manifest, root, checked runtime, semantic space and generation spec. It submits query texts through one multi-location query path and retains exact source-location/digest binding. This generic hit path uses `POINT` locators and its source-native sample-coordinate contract. It is not the `VIDEO_WINDOW` interval/result contract.

### 2.2 Accepted Personal Local VIDEO_WINDOW read/search path

The accepted search path is:

1. A completed Personal Local BUILD is addressed by `attempt_id`, `video_generation_id`, and `video_revision_id`. `video_revision_paths()` derives the sealed paths under the existing output root; generation and revision are separate path components (`experiments/persistent_local_index/video_persistence.py:127–145`).
2. `read_persistent_personal_local_video_snapshot()` validates the exact paths against the startup and attempt, requires the BUILD attempt and terminal record to be `SUCCEEDED`, enforces retention, verifies completion/reservation/artifact-inventory/seal and the immutable persisted rows, then returns a `ProfileNeutralVideoSnapshot` plus observed commitments (`src/vip_fvs/ordinary_v2_output_evidence.py:445–500`, `:500–625`). It is explicitly a read-only completed-artifact path; prepared BUILD inputs and BUILD consent are not replayed for search.
3. P1 `prepare_persistent_personal_local_search()` binds the query hash, one generation, one revision, completion and startup digests, historical attempt evidence, runtime/model identity, absolute expiry, and ceilings. It opens exactly one artifact snapshot and durably consumes one one-shot authorization before loader entry (`src/vip_fvs/personal_local_search.py:205–245`, `:257–322`, `:407–455`).
4. S1 `PersonalLocalSearchSession` verifies its parent-bound startup/completion/artifact identity before the call. Its closed parent authorization pins one generation and revision, source/build and implementation commitments, runtime/model identity, state-root path/device/inode, expiry and cumulative budgets. `search()` writes one durable query+constructor debit before deriving a P1 one-shot authorization and invoking the accepted opener/reader/runtime/query path (`src/vip_fvs/personal_local_search_session.py:69–135`, `:465–508`, `:534–624`). Failures retain the debit and observed outcome; no automatic refund or retry occurs. `open_existing_authorized_session()` cannot initialize or replenish state (`:652–686`).
5. `_load_personal_local_search_runtime()` verifies the direct-modality identity against the startup and P1 runtime/model profile and loads one checked direct-modality v2 runtime using the P1 construction gate (`src/vip_fvs/cli.py:704–740`). The loader currently accepts the exact `PersonalLocalSearchConstructionGate` type, validates it before model construction, and claims/completes the constructor through that gate (`src/vip_fvs/eg2_model_loader.py:305–340`, `:427–445`).
6. `search_video_window_snapshot()` validates `VIDEO_WINDOW` model, processor, encoder, D01, dimension, dtype, normalization and window/sampling/preprocessing/stream/time policy compatibility; it calls `runtime.embed_texts((query,))` once, revalidates, then scores the persisted vectors with `score_video_window_vectors()` (`src/vip_fvs/video_retrieval.py:80–113`, `:116–145`, `:257–302`). Existing single-revision ordering is descending score then expected ordinal and vector row ID (`:172–210`).
7. `VideoWindowSearchHit` preserves generation/revision, `VIDEO_WINDOW` profile/space, source digest, stream index, half-open source PTS interval, rational timebase, occurrence bindings, processor evidence and `MATCHED` classification; `binding_eligible` defaults false (`src/vip_fvs/video_retrieval.py:31–63`). The public projection keeps all occurrence bindings. Original-source playback remains separately mapped and only accepts exactly one verified source occurrence (`src/vip_fvs/personal_local_video.py:1790–1834`).

Thus the reusable seams are: exact completed-artifact reading and commitments; common startup/model identity; one controlled checked runtime constructor; the VIDEO_WINDOW query encoder; `score_video_window_vectors`; existing result provenance fields; and the S1 durable debit/outcome discipline. The generic point-index builder/query and its score contract are not selected as a Personal Local implementation seam.

### 2.3 Cross-snapshot score compatibility

One profile's normalized inner-product scores are comparable only after each artifact passes the same VIDEO_WINDOW compatibility checks: the same `video_generation_id`, `video_space_id`, checked profile fingerprint/runtime identity, representation kind, model/processor/encoder contract, D01 fingerprint, semantic/video space identity, dimension, dtype, normalization tolerance, window construction, sampling policy ID/version, preprocessing, stream selection and source-time policy. Matching vector dimensions alone is insufficient. The current helper checks these critical fields against one runtime; the multi-source consumer must check every member against the same runtime and a common immutable compatibility projection. The first version also requires one exact startup digest and one direct-modality identity digest for every member; revisions differ, the shared generation/profile does not.

Scores from distinct model/profile/space compatibility domains are never combined. No cross-generation calibration is defined here.

## 3. Selected physical design: immutable manifest over sealed VIDEO_WINDOW artifacts

### 3.1 Alternatives

| Design | Benefits | Costs and risks | Disposition |
|---|---|---|---|
| A. Build one physically consolidated `VIDEO_WINDOW` generation for the whole library | One combined read/score matrix; simple artifact enumeration after a complete build; global ranking is naturally in one generation | Existing Personal Local query/read contracts address one generation+revision and the BUILD seal authenticates that revision. A library successor would need a new multi-revision builder/aggregator, complete re-publication and a defined safe way to preserve or rebind each embedded window and its source evidence. It risks rebuilding or copying unchanged vectors and makes a changed membership appear to replace one large artifact. No accepted VIDEO_WINDOW contract currently proves incremental member reuse inside a consolidated successor. | Defer. Reconsider only if a measured query-time fanout problem justifies a separately specified pack/commit format that can reuse unchanged vectors without re-encoding. |
| B. One immutable library manifest references multiple compatible, independently sealed completed video revision artifacts | Reuses existing BUILD outputs without re-encoding unchanged videos; preserves their original attempt/completion/seal provenance; membership changes are explicit manifest successors; keeps per-revision failure and source evidence inspectable | Query validates and opens every selected artifact; requires a bounded aggregate byte/window/source budget and a shared compatible runtime; all members must be available and valid for the selected snapshot | **Selected initial design.** It adds a small shared library reader/ranker and aggregate authorization while preserving sealed member artifacts and existing readers. |

### 3.2 Snapshot identity and membership

The physical artifacts remain in the existing Personal Local attempt/generation/revision layout. A canonical immutable library snapshot document lives in a dedicated library-snapshot namespace under the same configured Personal Local state root. Its canonical digest is the library snapshot ID. No mutable `latest` pointer, directory scan, content-digest deduplication, or path discovery grants membership.

Each entry names one whole eligible sealed video revision artifact by derived identity `(attempt_id, video_generation_id, video_revision_id)`, and pins its startup, reservation, successful completion, artifact inventory, immutable manifest, database/vector/seal/admission commitments, expected source occurrence set, source revisions and source digests. It also pins the canonical `terminal.json` digest, `disposition=SUCCEEDED`, and exact `finished_at`; retention is recomputed from that pinned terminal time and the verified startup retention policy. This closes the terminal provenance chain instead of treating a completion record alone as proof of retention. The runtime derives artifact paths from the already verified startup output root and these identifiers; entries do not authorize arbitrary external paths.

An entry includes the complete occurrence membership of that artifact. The first version does not select a subset of rows or occurrence bindings out of a multi-occurrence artifact. If an artifact contains multiple verified source occurrences, all are included. Duplicate occurrence IDs across entries are refused. The consumer verifies actual sealed membership against the canonical entry before scoring.

Entries have canonical UTF-8 ordering by `(attempt_id, video_generation_id, video_revision_id)`. The snapshot pins the complete runtime/profile compatibility projection and shared startup identity. Required artifact retention deadlines are derived from each verified successful terminal time and retention policy; the aggregate searchable deadline is no later than the earliest member deadline or aggregate authorization expiry.

Membership additions, removals and source revisions publish a separate successor snapshot with a new canonical digest. Previously published snapshot documents and artifact bytes are never rewritten to apply a membership change. A removed member is simply absent from the successor snapshot; physical deletion/garbage collection follows existing retention and deletion authority separately.

### 3.3 Artifact reuse and publication

Adding one newly completed compatible artifact creates a successor snapshot referencing that artifact plus unchanged entries; it does not re-run window encoding on unchanged members. Removing an entry creates a successor reference set and likewise does not rebuild remaining embeddings. A source revision update references the new completed revision while retaining the older snapshot unchanged.

Snapshot publication first verifies the entire proposed membership and each member's completed Personal Local evidence; it publishes no snapshot if a required artifact is missing, changed, expired, corrupt, incomplete or incompatible. The publisher opens the snapshot namespace by directory descriptor with no-follow checks, writes the exact canonical bytes to a uniquely named temporary file in that same directory using exclusive creation, flushes and `fsync`s the file, then atomically links it to the final digest-derived name without replacement and `fsync`s the directory before reporting success. It unlinks the temporary name and syncs the directory again. A crash before the final link leaves only an ignored temporary; a crash after the link leaves either a complete digest-named file or a failed durability report, never a partially written final identity. If the final name already exists, the publisher reads it no-follow and accepts only byte-for-byte identical canonical content (idempotent same-digest publication); any mismatch is an integrity failure. Temporary-file cleanup is bounded, no-follow, and never grants membership. A failure before final publication leaves no complete snapshot identity.

## 4. Query and result contract

### 4.1 Query execution

An authorized search operates on exactly one selected snapshot digest and one checked VIDEO_WINDOW runtime identity. It performs these bounded stages:

1. Verify the canonical snapshot, configured state-root device/inode, membership digest, member count and every member's full completion/seal/artifact commitment, retention, whole-occurrence membership and compatibility. Before materializing any database, records, or vectors, no-follow `fstat` every committed file. Compare content digest and byte length with pinned artifact commitments; compare descriptor device/inode and before/after size/mtime/ctime only as race guards against replacement or mutation during the read, not as portable cross-machine artifact identity. Sum sizes using checked integer arithmetic across all members. Require `sum(vector-file bytes) <= max_vector_bytes`, `sum(expected window rows) <= max_window_rows`, and total artifact bytes, maximum per-file bytes, member artifacts, and distinct occurrences to remain within explicit aggregate-authorization fields. Bound resident-memory and temporary-file estimates against the aggregate authorization and common startup ceiling; effective limits are the componentwise minimum. Revalidate descriptors/metadata during the authenticated read. Do not silently omit a failed member.
2. Verify the aggregate authorization and implementation identities, reserve one durable query/constructor debit, and record the exact query digest and requested `top_k` before model-loader entry.
3. Load one checked runtime once through a sealed aggregate construction gate. Embed the query once with `embed_texts((query,))` and validate its dimension, finite values and normalization.
4. Revalidate the authorization and exact snapshot/member commitments at the existing pre-score and pre-result boundaries. Score the already verified member vector rows with the existing VIDEO_WINDOW normalized inner-product kernel. Do not call a one-revision search adapter once per member, since that would re-encode, multiply constructors, and apply the wrong one-revision authority.
5. Build and return one shared-core library result only after every candidate has source attribution and the complete all-or-nothing snapshot remains valid. Record success or a failed/partial observation outcome against the consumed debit. No failed debit is refunded.

The core search scores all rows under the authorized aggregate caps. This keeps global ranking exact and avoids top-k pruning errors when one window binds multiple occurrences. The existing persistence validator requires at least one valid occurrence binding for each expected window and rejects unknown/duplicate binding IDs; library admission repeats that invariant over sealed rows and rejects the entire artifact if any row is unbound. Query ranking expands a verified window into one result candidate per distinct occurrence binding. A multi-binding window therefore contributes one separately attributable occurrence candidate per binding, but none is playback-eligible because the native playback mapper requires exactly one binding. The same window score may appear once for each distinct verified occurrence, preserving duplicate files as different source results. `top_k` is applied after this occurrence expansion, over the complete global candidate set.

### 4.2 Deterministic global order

For each query, sort all occurrence candidates by:

1. Descending finite normalized-inner-product score.
2. UTF-8 bytes of `occurrence_id`.
3. UTF-8 bytes of `source_revision_id`.
4. UTF-8 bytes of `source_sha256`.
5. Numeric `stream_index`.
6. Exact rational source start time `Fraction(start_pts * timebase_num, timebase_den)`.
7. Exact rational source end time, using the same half-open interval coordinates.
8. UTF-8 bytes of `window_fingerprint`.
9. UTF-8 bytes of `video_generation_id`.
10. UTF-8 bytes of `video_revision_id`.
11. Numeric `expected_ordinal`.
12. Numeric `vector_row_id` (persisted as a non-negative SQLite INTEGER).

Then assign one-based final ranks and truncate to authorized `top_k`. Ties never collapse across occurrences, revisions, duplicate bytes, or source paths.

### 4.3 Proposed result identity

The new shared-core result binds `library_snapshot_sha256`, query digest, `VIDEO_WINDOW` compatibility/profile identity, and ordered candidates. Each candidate carries the member artifact's generation/revision, row/window identity, score, exact occurrence ID, source revision/digest, verified stream attribution, source PTS start/end-exclusive, rational timebase, processor/policy evidence and `MATCHED` evidence class. Result timing remains source-native search evidence, never a cut boundary. Semantic match alone does not enable playback or editing. The desktop and MCP interfaces map/display this one shared result; they do not add independent ranking or source resolution.

## 5. Aggregate Personal Local authorization

### 5.1 Existing authority stays closed

P1 `PersonalLocalSearchAuthorization` is an exact one-query grant for one generation+revision. S1 `PersonalLocalSearchSessionAuthorization` remains an existing multi-query session for one generation+revision. Neither may be repurposed by filling its revision fields with a library digest or by selecting one member and using its grant to search the rest. An adapter cannot widen either contract.

### 5.2 Proposed distinct authorization and session

The initial multi-source path requires a new closed `PersonalLocalLibrarySearchSessionAuthorization` and trusted local composition to create it once. Adapters and reopeners may only consume an existing stable record and its expected digest. It is a bounded aggregate search grant, not a new owner identity system or general authorization registry.

The canonical authorization pins:

- The exact library snapshot digest and state-root path/device/inode.
- The exact ordered member artifact set and each member's startup, reservation, preview/consent, completion, artifact inventory and immutable artifact commitments.
- The shared profile/runtime/model/processor/encoder/D01/VIDEO_WINDOW policy compatibility commitment.
- The P1, S1, library query/result implementation commitments and direct-modality identity digest.
- Stable delegated authorization reference, session ID, issue/expiry times and maximum monotonic per-query deadline.
- Maximum member artifacts, distinct occurrences, total window rows/vector bytes, `top_k`, total artifact bytes and maximum bytes per file.
- Cumulative query and constructor budgets, and aggregate RSS/MPS/temp ceilings bounded by the common Personal Local startup configuration. File-byte and memory/temp limits are also capped by corresponding verified startup ceilings when present. If an applicable startup ceiling is absent, the aggregate grant must carry an explicit finite limit; absence never means zero or unlimited.
- Existing retention semantics: no member may be returned after its own vector retention expires; the aggregate expiration is at most the earliest member expiry.

Use the existing Personal Local state root and serialized durable session debit/outcome discipline, scoped to the exact aggregate authorization digest. Each query reserves one query and one runtime constructor before the physical model load. One per-authorization lock/transaction serializes reservation and ledger append across concurrent callers; the debit record is durably committed before loader entry. The ledger records query hash, top-k, timestamp, constructor entries, query encoding attempts/successes or explicit unknown failure state. A crash after reservation but before construction leaves a consumed debit with an unobserved outcome. A crash after constructor claim records construction as attempted with unknown completion unless a durable completion event exists. A crash after query entry records the attempt and only success facts durably observed; recovery never infers success or refunds. Reopen/replay verifies the full hash chain and refuses duplicate debit sequence numbers or authorization/snapshot mismatch. Budget use survives process restart; there is no replenishment, silent fallback or implicit retry.

### 5.3 Loader boundary needed for the aggregate scope

The current controlled loader requires the exact P1 `PersonalLocalSearchConstructionGate` type for query-time model construction. Passing one member's P1 gate to the whole library would widen its scope. The design therefore requires a separately sealed aggregate library-search gate accepted through a distinct required loader argument, mutually exclusive with P1, BUILD and Strict Authority gates. There is no generic gate union, boolean bypass or fallback path. It must check the aggregate authorization digest, snapshot digest, profile/runtime identity, implementation commitment, expiry and durable debit before constructor entry and on completion. The P1 gate/type/argument path and all Strict Authority checks remain behaviorally unchanged.

This is a necessary small shared-loader contract delta for design planning. It does not authorize implementing it. Independent review should specifically challenge whether the explicit aggregate gate can be kept narrow and whether the current construction loader seam can support it without accepting a generic caller-controlled boolean or weakening exact gate types.

## 6. Failure and recovery behavior

| Condition | Required behavior |
|---|---|
| Snapshot absent, digest mismatch, duplicate occurrence or changed membership | Refuse the entire search before model construction; do not resolve a mutable alias. |
| Any required artifact missing, corrupt, symlinked, incomplete, expired or changed after pinning | Refuse the entire search; preserve the failing member and error class. No compatible subset fallback. |
| Any member has a different VIDEO_WINDOW profile or runtime compatibility commitment | Refuse the entire snapshot before loader entry. Create a separately versioned compatibility-domain snapshot only through explicit selection. |
| Any expected window has no valid occurrence binding | Refuse snapshot admission for that artifact; the current persistence validator already requires non-empty verified bindings for every expected window. Never invent IDs or group by partial identity. |
| A window has more than one valid occurrence binding | Emit one separately attributed candidate per binding. Preserve all result candidates, but playback remains unavailable because source mapping requires exactly one binding. |
| Query or constructor budget is exhausted, authorization expired, deadline exceeded, or resource ceiling exceeded | Fail closed at the boundary. Preserve prior debits and partial observations; no retry/refund. |
| Failure after debit, including model loading, query encoding, scoring or final validation | Record failed observed/unobserved outcome, expose no partial candidate list, and keep debit consumed. A deliberate new authorized attempt is required. |
| New member fails verification while publishing a successor snapshot | Do not publish the successor. Preserve all prior snapshots and complete artifacts. |
| Member retention expires or bytes are later removed | The old snapshot remains historical but is no longer searchable as complete. An explicit successor may omit/replace the member; no silent pruning. |

Resource samples retain current semantics: RSS/MPS/temp observations are sampled values, deadlines are checked at boundaries, and unobserved values are not represented as zero. These app-level limits are not claimed as continuous OS containment.

## 7. Minimum synthetic qualification before product release

No tests are authorized by this design alone. After the Architect approves a plan and implementation scope, model-free synthetic fixtures should prove at least:

1. Two distinct source revisions and occurrence IDs in two independently sealed Personal Local revision artifacts under one compatible profile, including one window with multiple occurrence bindings and duplicate-byte source occurrences that remain distinct.
2. The library manifest's canonical digest pins exact membership; additions/removals produce different successor digests and do not mutate prior snapshots.
3. Both artifacts verify completely before one aggregate loader entry; query embedding occurs exactly once; no per-source constructor or model load occurs.
4. Shared VIDEO_WINDOW scoring produces a correct global top-k across artifacts, with equal-score ties across members, unambiguous stable component-wise tie keys, and distinct occurrence outputs for byte-identical sources.
5. Each result retains exact artifact generation/revision, source revision/digest, occurrence ID, stream index, PTS half-open interval, rational timebase, `MATCHED` and non-binding status.
6. A changed/missing/corrupt/expired/incompatible member, ambiguous occurrence, or changed snapshot refuses the whole search and returns no partial successes.
7. Snapshot publication crash/reopen tests cover temporary residue, atomic final publication, directory durability, concurrent same-digest publication and mismatched existing bytes. Aggregate query/constructor budgets serialize concurrent debits; crash points before constructor, after constructor claim, during query and before outcome publication preserve consumed debit and explicit unobserved facts; restarts cannot overspend. Expiry and aggregate preallocation/runtime ceilings refuse at the proper boundary.
8. An eligible unchanged sealed artifact is reused by a successor membership snapshot without rebuilding its stored vectors.
9. Existing P1/S1 single-revision tests, accepted P2/P3 adapter tests, Strict Authority tests and source-provenance projections remain unchanged in behavior.

Passing these synthetic tests would not establish real-source access, actual-model behavior or retrieval quality, production operation, playback continuity, archive scale/latency or Gate promotion.

## 8. Rejected approaches and reconsideration triggers

- **Independent model construction per source:** rejected because the one compatible shared runtime and single query vector are sufficient; per-source construction repeats cost and creates more authority edges.
- **One P1/S1 session per source composed at the adapter:** rejected because each grant is pinned to one revision and P1/S1 budgets/session lifecycles would not express one aggregate snapshot or aggregate ceilings.
- **Using POINT multi-source APIs as the VIDEO_WINDOW engine:** rejected because its representation, interval evidence, source projection and persistence contracts differ.
- **Cross-generation raw-score federation:** rejected without exact representation compatibility and shared-space score evidence; not part of the initial physical design.
- **New vector database or parallel ranking stack:** rejected because the proposed shared core can read existing sealed snapshots and use the current VIDEO_WINDOW scoring kernel.
- **Partial-success query over a failed member:** rejected because it would silently redefine the selected membership set and falsely present a complete snapshot.

Reconsider physical consolidation if artifact fanout exceeds measured bounded read/latency budgets, if the user needs a single atomic library container, or if a verified copy-on-write packaging contract preserves exact source evidence and reuses unchanged vectors without re-encoding. Reconsider multi-compatibility snapshots only after a measured need and a defensible score-calibration method.

## 9. Smallest justified implementation frontier after design adjudication

If this design is accepted, the smallest dependency-ordered implementation starts with:

1. Closed canonical library snapshot document + write-once publication/verification, referencing whole eligible sealed revisions.
2. Aggregate search authorization/session/debit and exact-type loader gate, preserving P1/S1 readers and Strict paths.
3. One shared-core VIDEO_WINDOW library reader/ranker reusing the authenticated output reader, one checked runtime/query embedding, and `score_video_window_vectors`.
4. Shared library result/provenance contract and bounded synthetic tests.
5. Only after core acceptance, minimal MCP and desktop consumers of that shared result with no adapter-local ranking.

The exact files, plans, ownership boundaries and tests remain subject to the Architect's design adjudication. There is no approval for product source edits or runtime execution until a later explicit implementation directive.

## 10. Six-cycle decision record

1. **Evidence and intent:** accepted P1/S1 and sealed `VIDEO_WINDOW` retrieval establish one generation+revision at a time; the selected product scope requires one explicit library snapshot.
2. **Alternatives:** the consolidated generation and manifest-over-sealed-revisions options are compared in §3.1; B is selected because it preserves already-built vectors and existing provenance without a new vector store.
3. **Assumptions and authority:** common exact startup/runtime/profile is a conservative v1 constraint; P1/S1 grants remain single-revision; the aggregate gate and snapshot contract are proposals only.
4. **Dependencies and verification:** retain the sealed artifact reader, checked single runtime/query encoder, `VIDEO_WINDOW` score kernel and source projection; qualify the new manifest, aggregate authorization and ranking with synthetic fixtures in §7.
5. **Failure and recovery:** missing/invalid members fail the whole snapshot; digest-named snapshots and durable debit ledgers are immutable; crash, replay, concurrency and preallocation limits are explicit in §§3–6.
6. **Integration and stop:** only the ordered, bounded frontier in §9 may follow adjudication; source edits, tests, inference and implementation planning remain unauthorized until an explicit later directive.

## 11. Open review questions

1. Is requiring one exact Personal Local startup configuration and compatibility projection across all artifacts the right smallest initial scope, or should separately started but exactly compatible artifacts be admitted?
2. Should the shared result DTO expose each occurrence candidate as a flat ranked row or as a window object with an explicitly ranked occurrence-candidate list? Either serialization must preserve one global candidate order and must not make multi-binding windows playback-eligible.
3. Can the current exact-typed EG2 loader accept one new aggregate gate through a distinct argument without weakening P1 or Strict Authority boundaries?
4. Is read-once immutable in-memory snapshot use plus whole-member revalidation at existing pre-score/pre-return boundaries sufficient for changed-file/retention races, or should a later implementation define multi-artifact lock ordering and hold locks during query?
5. What user-facing action publishes/selects a library snapshot, and how does the Owner see the exact member set/expiry before delegated authorization is prepared?

## 12. Independent architectural critique

Independent read-only critique: `multi_source_design_critique` (thread `/root/multi_source_design_critique`; requested GPT-6 Luna Medium, effective model/reasoning observability `NOT_OBSERVED`). It reviewed the exact candidate based on `221555b071fe7b04a08b867810f31d8125eded85` and approved the overall direction for adjudication, with one high and four medium design gaps. All five were addressed above: terminal disposition/digest/finish time are pinned (§3.2); tuple tie sorting is explicit, including numeric persisted `vector_row_id` (§4.2); atomic no-replace snapshot publication and crash outcomes are specified (§3.3); the existing non-empty binding invariant is confirmed and multi-binding result/playback behavior fixed (§4.1, §6); artifact preflight distinguishes pinned content digest/length from local race guards and includes explicit finite aggregate authorization byte limits (§4.1, §5.2). The minimum qualification list includes publication crash/reopen, concurrent and crash-point debit accounting, cross-member ties, and multi-occurrence windows (§7). Targeted re-review found no fundamental gap; its final two precision notes (numeric row-ID order and explicit byte-limit/stat semantics) were incorporated and rechecked. The one exact-startup-digest restriction remains a conservative v1 bound; admitting compatible independently started artifacts is an explicit open design question (§2.3, §11). No critique finding is treated as Architect approval or implementation authority.
