# H3-C05 Multi-Source Retrieval Prebuild Audit

**Task:** `H3-C05-MULTI-SOURCE-RETRIEVAL-PREBUILD-AUDIT`
**Status:** `C05_PREBUILD_ORACLES_READY`
**Mode:** repository/source audit only; no product implementation or test execution
**Audit base:** `origin/main` = `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
**Separate task checkout inspected:** `/Users/yusuf/Repos/video-intelligence-pipeline`, branch `repair/h3-c02-batch008-findings-20261004`, at `9095573c3090700859a8c7f445b545f2daa9a358`
**Declared C05 core:** `h3-c05-core-v1.0.3`, SHA-256 `d9444931fe54abda8827b1a7b470d70d38ce214a5217fba46af28dc53ef3f511`
**Declared scoped locator contract:** `8dcbaaff709457652c9bc46ccf627f3854ae4f66c`

## Audit boundary and exact-input caveat

This audit records the core and locator fingerprint above as the task's declared contract inputs. Neither fingerprint nor a v1.0.3 C05 packet is present in the synchronized `origin/main` snapshot or the separate task checkout. The repository contains C05 v1.0.1 packets instead. The locator value is 41 hexadecimal characters and is therefore recorded as an opaque supplied fingerprint; its algorithm and covered bytes are not established by repository evidence. The exact v1.0.3 bytes and any v1.0.3-only locator changes could not be independently reconciled. The oracles below are grounded in the user's explicit task requirements and the separately identified source snapshot; launch must re-resolve the exact declared core and locator bytes before treating this audit as a coding authorization or changing behavior.

The audit did not assume that either hard dependency is built or available. The synchronized audit base `0f5b2c2` lacks `src/vip_fvs/semantic_index.py` and the multi-source manifest API; those are dependency-owned interfaces, not current-base facts. In the separate 909… task checkout, `SemanticIndexEngine` and `MultiSourceManifest` APIs are present, but `query_local_index(...)`, `index_local_source(...)`, `query-local`, and `query-multi` are not implemented; no accepted C04 recovery handoff was observed. `C05_PREBUILD_ORACLES_READY` means only that the prebuild interface/oracle map is ready. It is not a dependency-ready or implementation-green claim.

## Current retrieval seams

1. In the separate 909… task checkout, `src/vip_fvs/semantic_index.py` defines the stable `SemanticIndexEngine` protocol: generation spec construction, source indexing, and query. Its `query(...)` method accepts the index root, generation spec, text sequence, text embedder and `top_k`; its adapter delegates to persistent `query_generation`. This module is absent at audit base `0f5b2c2`; C05 may consume the query operation through this seam only after the exact B04 dependency output is accepted.
2. `experiments/persistent_local_index/search.py:query_generation` is explicitly read-only, accepts only text queries and a text embedder, opens the persisted generation for query, and materializes `SearchHit`s. `SearchHit` carries `query`, `rank`, `score`, `row_id`, `source_path`, `source_sha256`, PTS/timebase, human timestamp, and thumbnail path/status.
3. `src/vip_fvs/retrieval_adapter.py:retrieve(...)` is unsuitable for C05 as-is: it calls `index_inputs(...)` before `query_generation(...)`. C05 must not call it unless a separately verified read-only query-only adapter is added; it must not reach into the indexing call point as a shortcut.
4. Current `src/vip_fvs/cli.py` has `run`, `prepare-real`, `resume-real`, and `preview-real`. `run` combines single-source index/query and stages. The observed parser has no `index-local`, `query-local`, or `query-multi`; C05 must add `query-multi` without changing existing command meanings or relying on `run`.
5. At both inspected heads, coordinator-level `index_local_source(...)` and `query_local_index(...)` were absent. The B05 packet requires these operations to use the B04 seam and explicit checked runtime/semantic-space inputs. Their final signatures and result classes are a B05 output and must be consumed from its exact accepted handoff, not guessed here.

## Manifest identity and hit binding oracle

In the separate 909… task checkout, `src/vip_fvs/source_adapter.py` defines immutable `SourceManifestEntry` and `MultiSourceManifest` values. Each entry carries `revision_id`, `content_id`, `source_path`, `source_sha256`, stream selection, inventory digest, policy/custody references, and optional inventory artifact identity. The manifest carries canonically ordered entries and `manifest_digest`. Its loader validates closed fields, canonical bytes, duplicate JSON keys, unique revisions, unique exact locators, and recomputed SHA-256 without opening listed source files. These APIs are absent at audit base `0f5b2c2`; treat them as required accepted C04/C01 dependency outputs, not as interfaces available on that base.

The candidate must bind to the exact manifest snapshot and the exact occurrence selected from it. For each hit, lookup MUST use the hit's exact locator string and `source_sha256` together. Accept only one exact pair, then project that entry's `revision_id` and `content_id`. Do not normalize, resolve, case-fold, or otherwise rewrite the locator as part of matching. Refuse if there is no match (outside-manifest hit or path/digest mismatch) or more than one match; never infer a revision from digest alone. Carry the pinned `manifest_digest` into the result and candidate binding so a later manifest revision cannot silently rebind the ranking. The binding behavior is an oracle; its implementation depends on the accepted manifest API from C04/C01.

The manifest enforces locator and revision uniqueness, but does not require source digests to be unique. Two paths with the same digest are separate occurrences and remain separate candidate identities. A suitable logical occurrence identity is the exact manifest revision plus exact locator and digest under the pinned manifest digest; do not key/deduplicate by digest. Preserve separate hit rows/ranks when both occurrences are returned.

## Candidate and evidence rules

Every ranked result must contain enough values to reproduce its binding: query, deterministic rank and score, exact `revision_id`, `content_id`, locator, `source_sha256`, `manifest_digest`, `generation_id`, `space_id`, and source sample PTS/timebase plus timestamp/thumbnail state when present on the hit. Candidate constants are exactly `evidence_class="MATCHED"` and `binding_eligible=false`.

PTS, timebase, human timestamp and thumbnail data are retrieval locator/candidate metadata only. C05 does not promote them to source-native `MEASURED` evidence, a `source_pts` interval, a frame-accurate boundary/cut, refinement, or an editorial choice. Null/missing optional metadata remains null/not observed; it is not synthesized.

## B05 interface dependency map

### `C04_READY_INTERFACE_REQUIREMENTS`

C04's required deliverable is recovery orchestration, not a query surface. Its accepted output must provide a closed-schema `MultiSourceRunJournal` and operation records bound to exact previous/current manifest digests plus `generation_id` and `space_id`; deterministic operation IDs from canonical action/locator/old-new digest/revision inputs; canonical atomic journal persistence; exact manifest-pair and generation/space validation on start/resume; explicit failure/deferred state; and the frozen replay rule for a side effect that may have happened before its COMPLETE journal write. Before each writer resume, SQLite remains authoritative for committed vector rows/bytes and existing tail reconciliation runs before resuming. C04 must not introduce a daemon, queue, database, or background worker.

For C05, the accepted C04 state is an alignment check, not permission to run recovery or indexing: the persisted manifest C05 loads and the generation/space it queries must be the exact current snapshot/identity represented by accepted C04 output. C05 itself does not load or resume the journal, replay operations, reconcile tails, or write the journal. If C04 is unavailable, failed, stale, or its manifest/generation/space identity cannot be aligned to the query target, C05 is blocked before implementation/query execution.

### `B05_READY_INTERFACE_REQUIREMENTS`

C05 may proceed only after the accepted B05 handoff provides all of the following, with exact commit/head and contract fingerprints:

- The B04 `SemanticIndexEngine` query seam and a checked runtime/semantic-space supply sufficient to invoke text query against an already-existing generation. No second search implementation or direct persistent-index engine imports from C05.
- `query_local_index(...)` as a query-only coordinator API with no source-path requirement, no indexing, and stable `generation_id` and `space_id`. It must expose hit values sufficient for exact manifest binding: query, rank, score, exact source locator, source digest, row/sample identity, PTS/timebase and timestamp/thumbnail state (nullable if not observed). The concrete signature and wrapper types must come verbatim from the B05 handoff.
- `index_local_source(...)` remains distinct and is used only to establish B05's index operation; C05 does not call it. The C05 orchestration path must be auditable as query-only.
- Additive `query-local` CLI exists and is kept semantically separate from C05's new `query-multi`; the C05 parser/dispatch layer can add the latter without repurposing `query-local` or the combined `run` command.
- B05's machine-readable query summary includes stable generation/space identity, counts/hits and provenance; repeated query calls against the same index/spec retain the same generation/space identity and do not invoke index/decode/image-embed work.
- Real runtime use remains explicit and fail-closed; fake/test seams are injectable and visibly synthetic, never silently substituted for an absent runtime.

The exact B05 outputs C05 consumes are: **(1)** query-only coordinator callable + exact signature; **(2)** checked query runtime / `SemanticSpace` or equivalent explicit input; **(3)** `generation_id` and `space_id`; **(4)** ordered hit rows with locator+digest and required hit metadata; **(5)** deterministic serializable query summary/result contract; **(6)** additive CLI dispatch boundary and parser compatibility surface; **(7)** accepted B05 commit/head and changed contract fingerprints. No B05 indexer output, source path, source authorization, or B05 indexing result is required by C05 query execution.

### `B05_BLOCKED_EFFECT_ON_C05`

If B05 is blocked, absent, stale, or its exact handoff cannot be verified, C05 is **blocked from implementation and CLI wiring**. Do not implement a parallel `SemanticIndexEngine` query path, call `retrieval_adapter.retrieve`, redefine `query-local`, invoke `index_local_source`, or create a temporary direct persistent-index adapter. Keep this oracle map and mark dependency status `BLOCKED_B05_INTERFACE`; do not claim C05 implementation ready. If B05's final hit fields cannot support exact locator+digest binding or stable generation/space identity, record a contract delta and stop for reconciliation. The same hard-build rule applies independently to C04; its absence blocks launch even if B05 is ready.

## Read-only query sentinels

The C05 integration oracle should inject spies/fakes at the engine/runtime boundaries and prove that one or repeated `retrieve_multi_source(...)`/`query-multi` calls:

- call only generation-spec/query operations; never `index_source`, `index_inputs`, manifest save/write, source inventory, source digest reads, probe, decode, image embed, refinement, editorial, render, or QC;
- load and verify the persisted manifest bytes without opening any `entry.source_path`;
- leave the persistent index's generation manifest, SQLite rows/state, vectors, thumbnail files, and generation directory contents/metadata unchanged (snapshot hashes/stat identity before and after; ignore external access-time effects if the filesystem updates them);
- bind every returned hit to one exact manifest entry and fail closed on foreign locator, foreign digest, path/digest mismatch, or ambiguous pair;
- keep duplicate digest occurrences at different locators distinct;
- preserve identical `generation_id` and `space_id` across repeated queries against the same extant generation/space.

A query failure must not create an empty generation or repair/truncate a vector tail. Read-only means no durable writes, including “helpful” manifest refresh or index repair.

## CLI oracles

- Existing current commands remain distinct: `run`, `prepare-real`, `resume-real`, `preview-real`.
- B05 adds `index-local` and `query-local`; their accepted exact flags/signatures are B05-owned. `query-local` needs no source argument.
- C05 adds `query-multi` with a persisted manifest argument plus text query and the B05-owned existing-index/runtime inputs. It requires no source media path and does not re-index.
- `query-multi` emits one deterministic JSON summary with manifest digest, generation/space identity, and ordered candidate projections; fail closed rather than emitting a partial candidate if any returned hit fails binding.
- No command alias or default may route `query-multi` through combined `run`, source indexing, or any probe/refinement/render flow.

## Potential contract deltas and launch gates

1. **Input/version reconciliation:** the requested v1.0.3 core digest and locator-contract fingerprint are not present in inspected refs. Obtain and hash-check their exact bytes at launch; reconcile any changed locator rule before coding.
2. **Hard dependencies:** C04 and B05 are not accepted/verified at this audit head. Require both exact READY handoffs, heads, and produced contract fingerprints before launch.
3. **Retrieval adapter:** existing `retrieve(...)` is index-then-query; confirm the accepted B04/B05 query-only route replaces it for C05 without changing legacy callers.
4. **Occurrence uniqueness:** user requires duplicate digest occurrences to remain separate. Ensure C04's persisted manifest preserves that property and the index hit metadata preserves exact locator+digest for each occurrence.
5. **Generation selection:** exact B05 query input for selecting/validating the extant generation is not frozen in the inspected packet. Reconcile exact signature/identity behavior; do not assume a query API silently creates missing generations.
6. **Writable side effects in query open:** audit query-generation open code and enforce before/after sentinels so missing index, stale tail, or mismatched spec refuses without persistent repair.

## Future write paths (excluded from C05)

`index-local` / `index_local_source(...)` and C04 multi-source reconciliation/recovery are the only expected index-writer surfaces in this dependency chain. Manifest creation/saving belongs to its inventory/reconciliation owner. C05 is strictly a consumer: manifest loading and index querying only. There must be no C05 write path to source media, manifest, index generation, vectors, SQLite, thumbnails, run journal, editorial artifacts, or rendered output.

## Verification scope

No product tests, media probes, model loading, index queries, or other runtime actions were run for this read-only prebuild audit. Before a later C05 implementation completion claim, the frozen C05 focused oracles and B05 query/index regression must be run against the exact combined candidate as required by the reconciled launch packet.
