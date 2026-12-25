# VIP AI-first Local Discovery and MCP Implementation Plan

> **For future authorized implementation:** Steps use checkbox (`- [ ]`) syntax for tracking. This document is a plan, not implementation authority.

**Goal:** Deliver a shared local retrieval core used by direct search, an independently runnable read-only MCP service and a visual library, with versioned quality-first indexing and source-attributed candidate evidence.

**Architecture:** Preserve VIP’s immutable `SemanticSpace`/`GenerationSpec`, persistent index, source manifest and native temporal authority. Start with an eligible existing compatible generation and `retrieve_multi_source`, after validating schema-specific generation attestation and manifest/space binding. A shared discovery service will back the direct local CLI, a thin independent MCP process and later the desktop UI. Separate persisted visual embeddings, local query-text inference, external generative AI and new video indexing as distinct capabilities. Canonical retrieval and EG2 compatibility work proceed on dependency-safe frontiers; neither is an artificial prerequisite for the other.

**Tech Stack:** Existing Python VIP modules, persistent local index, current validated runtime and CLI. Select and pin one supported MCP SDK when implementing its adapter. Desktop framework and provider/account integration remain open pending code/docs review.

**Spec:** [2026-12-01 VIP AI-first MCP retrieval design](https://github.com/Centaurioun/video-intelligence-pipeline/blob/3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d/docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), [Product](https://github.com/Centaurioun/video-intelligence-pipeline/blob/3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d/PRODUCT.md), [Charter](https://github.com/Centaurioun/video-intelligence-pipeline/blob/3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d/docs/project/00_PROJECT_CHARTER.md), and [Phase 1 reconciliation](./01-reconciliation.md).

## Global Constraints

- Verified remote baselines: canonical VIP main `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d` and spike main `78a34995af8521955924200ae314b7d474107b02`. Start implementation from a fresh, exact, clean canonical baseline in an isolated supported worktree; do not use dirty Phase 1 checkouts.
- This plan authorizes no implementation. The Owner authorizes substantial implementation blocks; within an authorized block the Architect resolves ordinary engineering choices. An authorization must identify the permitted block, base and operational limits. This plan itself grants no implementation, dependency installation, model/provider activity, protected-media read/decode, archive indexing, production, merge or Gate promotion.
- Keep source media immutable. Do not publish private source paths, hashes, media, vectors, manifests, indexes or unapproved derived data.
- Preserve evidence classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED` and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a state.
- Exact locations require source-native integer PTS, rational timebase, source revision and stream. Never derive VFR identity from `seconds × nominal FPS`.
- Model/provider timestamps, scores and descriptions are candidate evidence, not exact temporal/editorial truth. A score is not a probability.
- Never mix `SemanticSpace` values. Model, processor, preprocessing or sampling change gets a new generation. Preserve previous generations.
- First MCP surface is bounded read-only discovery. No unrestricted FS, shell, source editing, hidden provider disclosure or quota bypass. Local MCP does not imply remote AI/storage is local.
- Direct local search works without GUI or external AI. MCP is independently runnable without GUI.
- Missing source, cache, index, provider and evidence are separate states. A detached disk is not deleted content.
- Preserve historical editing/QC implementation and evidence. Gate 3 remains parked with no state change.
- Follow current AGENTS, security, source authority, Git and resource procedures. Do not override malformed injected Git configuration; stop the affected Git lane if it recurs.
- Use current installed dependencies. Do not assume an MCP SDK/version or install dependencies until separately authorized.

## Review Focus

1. A point sample is reported as an interval: test temporal kind and evidence-backed PTS bounds. The initial point milestone does not complete moment discovery; a later interval capability needs attributable persisted/native boundary evidence.
2. Different model spaces are mixed by equal dimension: refuse by generation/space ID.
3. Occurrence identity is guessed: preserve unresolved state or refuse attribution; reuse existing eligible v1 recovery with verified source-manifest evidence. Preserve identical content as distinct occurrences.
4. Missing/detached source/cache implies deletion: retain index evidence and separate availability.
5. MCP/AI broadens data access: bound query/result counts after multi-occurrence expansion, preserve constraints, deny arbitrary path/shell tools and require applicable authority. Expose policy-controlled opaque references only; resolve internal paths locally.
6. Preview pixel/FPS arithmetic is used for temporal truth: UI hover is navigation only; exact time resolves through source-native PTS.
7. Generation compatibility is inferred from vector dimension or legacy query success: validate schema-specific attestation, manifest-to-generation and semantic-space binding, use the correct existing query path, propagate required attestation evidence and fail closed on missing/mismatched evidence.
8. Existing-index-only is described as inference-free: disclose local query-text embedding requirements and the checked runtime’s image-embedding callable requirement; do not load visual machinery unnecessarily or fake a runtime.

## File Structure

Verified existing seams to reuse/change only when required:

- `src/vip_fvs/semantic_index.py` — `SemanticIndexEngine`, `PersistentLocalSemanticIndexEngine`.
- `src/vip_fvs/multi_source_retrieval.py` — `retrieve_multi_source` and source-bound candidates/results.
- `src/vip_fvs/source_adapter.py` — manifest binding and occurrence recovery.
- `experiments/persistent_local_index/{model_space,search,indexer,storage}.py` — generation identity, query, indexing and transactional persistence.
- `src/vip_fvs/cli.py` — existing `query-multi` handler.
- `src/vip_fvs/multi_source_lifecycle.py` — unchanged/changed/unavailable/removed source reconciliation.
- `src/vip_fvs/local_preview.py` and `src/vip_fvs/ffprobe_frame_rows.py` — preview and source-native frame contracts; reuse only after exact compatibility review.
- `src/gate0/inventory.py`, `src/gate3/{pts,rational,temporal}.py` — identity, timebase and temporal authority.

Relevant existing tests: `experiments/persistent_local_index/tests/test_search.py`, `test_model_space.py`, `test_storage.py`, `test_source_lifecycle.py`; `tests/vip_fvs/unit/test_multi_source_attribution.py`, `tests/vip_fvs/integration/test_multi_source_retrieval.py`, `test_multi_source_lifecycle.py`, `test_product_index_query.py` and `test_multi_source_operator.py`.

Proposed additions (not current interfaces):

- `src/vip_mcp/server.py` and `src/vip_mcp/tools.py` only if current packaging supports a separate MCP package cleanly.
- A focused `src/vip_fvs/search_result.py` only if existing candidates cannot safely represent required point/interval, availability, raw-query and provenance fields. Prefer extending/adapting current response if compatible.
- Alias lookup must reuse an existing canonical term facility if one exists at the authorized implementation base.
- Desktop source path/framework is not yet established. Do not create an empty package to reserve a name.
- Add MCP dependency/config/entrypoint only after official SDK docs and repository packaging are checked.

Current verified retrieval contract is `retrieve_multi_source(index_root, manifest, query, *, runtime, semantic_space, engine, top_k, ...)->MultiSourceRetrievalResult`. `PersistentLocalSemanticIndexEngine.query()` currently does not expose `expected_attestation_sha256`, while `query_multi_locations()` does; schema-dependent generation attestation must not be bypassed or downgraded. New code must extend/adapt the existing seam only where a required state cannot be represented. Do not guess SDK names or change current API incompatibly.

## Dependency Plan

```text
T0 fresh baseline/runtime/index eligibility
 ├─ T1 existing-index shared retrieval and result contract
 │   └─ T2 direct local query result/availability semantics
 │       ├─ T2b attributable interval candidates (later milestone)
 │       ├─ T3 standalone read-only MCP adapter
 │       ├─ T6 visual desktop over shared results
 │       └─ T7 bounded language/optional AI query layer
 ├─ T4 future bounded indexing evidence
 │   └─ T5 versioned profile/lifecycle adaptation (indexing/model activity only under explicit block authority)
```

T1–T3 deliver headless retrieval without a desktop. T4/T5 and EG2 compatibility form a separate frontier; they are not a prerequisite to a compatible canonical generation, and canonical baseline work is not a prerequisite to safely reusing qualified existing EG2 artifacts. If no eligible index/runtime is authorized, show `UNAVAILABLE`; a synthetic fixture proves only plumbing, not retrieval quality. T6 never owns retrieval/source identity. T5 indexing or model work is protected activity and must be explicitly included in the Owner-authorized block.

---

### Task 0: Fresh baseline, runtime and index eligibility

**Files:** Read current `AGENTS.md`, `docs/INDEX.md`, current Product/charter/handoff, governing design, `src/vip_fvs/cli.py`, `semantic_index.py`, `multi_source_retrieval.py`. No code or test file.

**Interfaces:**
- Consumes: Owner authorization for the substantial block containing this preflight, clean exact canonical baseline, configured runtime and existing assets/index only if already available and explicitly in scope.
- Produces: preflight with base SHA, runtime identity/availability, eligible index generation/space and schema/attestation state, manifest binding, source/preview/provider states; or precise unavailable states. Do not publish private identifiers.

- [ ] Verify exact implementation base through supported worktree/Git workflow. Do not override injected configuration. If the known Git error recurs, stop Git operations and retain sanitized evidence.
- [ ] Inspect runtime configuration without opening media/model assets.
- [ ] Confirm generation schema, required attestation, manifest-to-generation and semantic-space binding only through authorized non-sensitive metadata; select the compatible existing query path and verify attestation propagation. Do not query or mutate.
- [ ] Record local query-text inference separately from persisted visual embedding availability, external generative AI, and new indexing. Confirm the checked runtime image-embedding callable prerequisite without loading visual-processing machinery unnecessarily.
- [ ] If runtime/index is unavailable, report the specific prerequisite. Do not download, rebuild, or use unrelated local state.

Acceptance: authority and exact base recorded; availability states are honest; no media read, inference, index write, dependency change or merge.

---

### Task 1: Existing-index shared retrieval contract

**Files:** Reuse `src/vip_fvs/multi_source_retrieval.py`, `semantic_index.py` and `source_adapter.py`; modify only if needed. Tests: existing `tests/vip_fvs/unit/test_multi_source_attribution.py` and `experiments/persistent_local_index/tests/test_search.py`; add `tests/vip_fvs/unit/test_existing_index_service.py` only if a new seam is justified.

**Interfaces:**
- Consumes: schema-qualified `SemanticIndexEngine.query`, immutable `SemanticSpace`/`GenerationSpec`, bound `MultiSourceManifest` and injected checked local runtime with text and required image-embedding callable.
- Produces: shared discovery service over `retrieve_multi_source(...)->MultiSourceRetrievalResult` against an existing generation. Query must not call `index_source`; it may perform local query-text embedding inference.

- [ ] Write failing fixture tests for schema-specific generation attestation, manifest-to-generation/space binding, correct query-path selection and propagation/verification of attestation, plus source attribution, generation/space ID, PTS/timebase/stream, `MATCHED` evidence, preview state and stable ranking.
- [ ] Run the focused tests and verify they fail for the target gap.
- [ ] Implement the smallest shared query adapter over `retrieve_multi_source` and `PersistentLocalSemanticIndexEngine`. Do not add another vector store.
- [ ] Add negative tests for missing/mismatched attestation, model-space mismatch, stale manifest, absent index, missing/ambiguous occurrence and score-as-probability misuse. Fail closed; do not bypass attestation or downgrade schema.
- [ ] Assert no source decode, index mutation, stale rows or unbounded result count.
- [ ] Refactor only after tests pass; preserve current `query-multi` JSON fields or version a breaking response.

Run after confirming paths at clean base: `python -m pytest tests/vip_fvs/unit/test_multi_source_attribution.py tests/vip_fvs/integration/test_multi_source_retrieval.py experiments/persistent_local_index/tests/test_search.py -q`  
Expected: PASS including new focused red/green cases.

Failure: incompatible generation refuses; no silent space fallback or auto-index.

---

### Task 2: Local query and temporal/availability semantics

**Files:** Extend `src/vip_fvs/cli.py` only if current `query-multi` cannot express the response. Tests: `tests/vip_fvs/integration/test_product_index_query.py`, `test_multi_source_operator.py` and focused CLI tests.

**Interfaces:**
- Consumes: bounded `query-multi` request, compatible existing index/manifest and local runtime.
- Produces: candidate ID, verified occurrence/revision, generation/space, `MATCHED` basis, source-native point PTS/timebase/stream, explicit point or supported interval kind, and separate source/index/preview/provider availability.

- [ ] Add failing tests for match, no match, missing index/source/cache, missing occurrence and point-only result.
- [ ] Run and confirm temporal/availability assertions fail before implementation.
- [ ] Label current hit as a point candidate. Emit interval boundaries only with a source-native persisted interval contract; otherwise mark interval unavailable.
- [ ] Prove direct local search works without GUI/provider and query does not index/decode.
- [ ] Run existing product query/operator regressions.

Run: `python -m pytest tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/integration/test_multi_source_operator.py tests/vip_fvs/integration/test_multi_source_cli.py -q`  
Expected: parseable backward-compatible JSON; detached source differs from deleted source.

Rollback: preserve old keys; version response for semantic breaking changes.

---

### Task 2b: Attributable interval candidates

**Files:** First inspect existing VIP temporal/interval contracts and current multi-source candidate representation. Reuse them if they meet source-native evidence and identity requirements; add no parallel boundary model without demonstrated need. Tests must use synthetic PTS/timebase fixtures.

**Interfaces:**
- Consumes: point retrieval candidates plus source-native temporal evidence tied to verified occurrence, revision and stream.
- Produces: a bounded interval candidate only when persisted evidence supports both boundaries and attribution; otherwise preserve a point with explicit interval-unavailable status.

- [ ] Reuse existing occurrence-recovery mechanisms for eligible v1 manifests; do not manufacture occurrence IDs when evidence is insufficient.
- [ ] Never default an unestablished stream index to zero; preserve distinct occurrences of identical content.
- [ ] Add negative tests for missing/ambiguous occurrence, absent stream, unsupported temporal evidence, invalid/nonmonotonic PTS, and point-only matches.
- [ ] Add positive tests that both interval boundaries carry source-native integer PTS, rational timebase, source revision, occurrence and stream.
- [ ] Preserve `MATCHED` as candidate evidence; interval derivation does not promote the match into exact editorial truth.
- [ ] Bound results after occurrence expansion and return a point when interval evidence cannot be established.

Acceptance: no interval is fabricated around a point match; every returned interval is attributable and verifiable against native source timing. This is a later engineering deliverable after the initial point-retrieval slice.

---

### Task 3: Standalone bounded read-only MCP server

**Files:** Proposed `src/vip_mcp/server.py` and `src/vip_mcp/tools.py` only if packaging supports them. Add `tests/vip_mcp/test_tools.py` and `test_server_smoke.py` only within an Owner-authorized MCP implementation block. Modify package config only after SDK selection.

**Interfaces:**
- Consumes: same injected local runtime, `SemanticSpace`, existing index/manifest and `retrieve_multi_source`; tool inputs are bounded query text and integer limits.
- Produces: initial `search_moments(query, top_k)` and candidate detail/availability only through policy-controlled opaque references with local resolution. Never return internal source/thumbnail paths, source hashes or unrestricted filesystem locators.

- [ ] Consult official MCP SDK and Codex configuration docs current at implementation time. Pin one supported SDK, transport and process config; verify repository packaging. No inferred subscription/API eligibility.
- [ ] Write handler tests using synthetic fixture generation and injected runtime stub. Assert count bounds after multi-occurrence expansion, opaque-reference policy, no source/thumbnail paths or hashes, no GUI/provider/network, no arbitrary path/shell, unknown-ID refusal and minimal response.
- [ ] Run tests and confirm the unimplemented behavior fails.
- [ ] Implement a thin adapter delegating to existing retrieval. Do not duplicate index/search/model-space code.
- [ ] Run standalone launch/handshake with synthetic fixture only and verify current supported Codex client config without protected data.
- [ ] Run existing retrieval regressions and MCP tests; provider absence leaves local CLI usable.

Expected verification after SDK is chosen: `python -m pytest tests/vip_mcp -q`, verified server --help, and the official SDK’s local protocol smoke command. No exact SDK/version is asserted here.

Failure: MCP failure leaves direct local search intact; malformed config fails closed; no writes in v1.

---

### Task 4: Bounded future indexing-quality evidence

**Files:** Existing reports/spec only until an Owner-authorized quality-evaluation block. Keep results in a new authorized run folder; never put private source records in this planning packet.

**Interfaces:**
- Consumes: existing authorized historical evidence, immutable model/runtime/profile IDs, and a small independent relevance/hard-negative judgment set if available.
- Produces: evidence-qualified profile recommendation or explicit “insufficient evidence”; proposed versioned `GenerationSpec`, never silent default mutation.

- [ ] Inventory existing evidence by source/version, query, judge, independence and limitations. Do not repeat ACC-02/PANEL-03/LIVE-04 or the completed ten-video study.
- [ ] Define the smallest paired subset spanning context, short motion, difficult stage/dark/distant view, non-dance/social footage and hard negative. Reuse judgments only if independence/authority are verified; do not request hundreds of labels.
- [ ] Before any comparison, freeze in the approved protocol: paired comparison design and candidate opportunities; one primary retrieval-utility metric and its valid denominator; the minimum meaningful improvement and its evidence-based rationale; resource ceilings for time, memory, storage and compute; and an inconclusive-result rule. Record these before measurement. Do not assign numeric thresholds during this Phase 1 plan revision.
- [ ] Freeze query wording, candidate opportunities, source/revision and model/runtime before pair comparisons.
- [ ] Vary independently: (a) window length; (b) stride/overlap; (c) frame interval/density; (d) frames actually retained per embedding; (e) visual token budget; (f) full-frame/ROI; (g) pose sampling/visibility/association; (h) retrieval/dedup/fusion. Track pose configuration and provenance separately; pose evidence does not itself establish a semantic embedding space. Prior 16/32-frame and 140/280-token runs inform hypotheses only; validate supported configurations.
- [ ] Screen one factor at a time against a fixed baseline; run a small interaction follow-up only for credible gains. Keep pose/ROI separate from denser sampling.
- [ ] Record precision@k/first useful hit, temporal relevance, false positives, valid-denominator coverage/abstention, duplicate hits and measured elapsed time/peak memory/storage/vector count. No nominal archive count is measured runtime.
- [ ] Run real-media decode, inference, evaluation, dependency change or re-index only when explicitly covered by Owner block authorization. Choose higher cost only when it improves useful retrieval; otherwise retain current version.

Acceptance: every variable is independent in the protocol; history, new measurement and conjecture are separated; insufficient labels yields “no winner,” not more sampling.

Failure/rollback: inconclusive profile decision retains current generation; do not start full archive work.

---

### Task 5: Compatibility-first EG2 integration and versioned profile/index lifecycle

**Files:** Reuse/modify `experiments/persistent_local_index/model_space.py`, `indexer.py`, `storage.py`, `src/vip_fvs/multi_source_lifecycle.py` and `multi_source_index.py`. Use existing persistence/lifecycle tests.

**Interfaces:**
- Consumes: verified trustworthy existing EG2 configuration/provenance where available, immutable `SemanticSpace`/`GenerationSpec`, source manifests/revisions, PTS/timebase/stream and approved profile decision. Any model, media or index operation must be included in Owner block authority.
- Produces: compatibility disposition for existing derived artifacts (reuse, evidence-preserving adaptation, isolation or specifically authorized recomputation); if qualified, a separate generation with resumable per-source state, unchanged-source reuse, explicit coverage/failure status and safe activation/rollback.

- [ ] First establish compatibility from trustworthy config/provenance; prefer reuse of qualified existing derived artifacts, then adapt/migrate records only when identity remains evidenced, isolate unqualified records, and consider recomputing only affected artifacts under separate authorization. Never manufacture model-space identity retrospectively.
- [ ] Write failing tests for compatibility evidence acceptance/refusal, unchanged reuse, changed source revision, changed model/profile, interrupted source, missing disk, stale manifest and restart.
- [ ] Verify each fails on the intended contract.
- [ ] Implement the smallest delta using existing transactional generation paths and one writer per generation.
- [ ] Verify missing disk is `UNAVAILABLE`, not deletion; changed source/config produces a new affected derivation; previous generation remains queryable.
- [ ] Run model-space/storage/search and multi-source lifecycle/recovery regressions.

Run: `python -m pytest experiments/persistent_local_index/tests/test_model_space.py experiments/persistent_local_index/tests/test_storage.py experiments/persistent_local_index/tests/test_source_lifecycle.py tests/vip_fvs/integration/test_multi_source_lifecycle.py tests/vip_fvs/integration/test_multi_source_recovery.py -q`  
Expected: PASS on authorized fixtures only.

Rollback: abort incomplete new generation and retain old manifest/index as authority.

---

### Task 6: Visual product frontier (split into independent deliverables)

**Files:** Verify actual UI owner/framework and Video Hub fork before choosing files. Reuse existing VIP preview/PTS code only after exact compatibility check. Do not invent an app package path.

**Interfaces:**
- Consumes: shared candidate/result, source/timebase/PTS/interval status, preview reference/status and local availability.
- Produces: the deliverables T6a–T6e below. They share result/source contracts but each has separate ownership, acceptance and rollback. The desktop framework, UI paths and test runner remain evidence-dependent and are not invented here.

- [ ] Verify current UI framework, fork, pinned Video Hub components, license and cache contracts. Fork identity may remain not observed.
- [ ] T6a Preview engine/cache: source revision and preview configuration bind each cache entry; tests assert changed revision/config never serves stale preview, missing preview is explicit, and preview work never changes the index.
- [ ] T6b Visual library and original playback: tests assert original source remains immutable, a detached source preserves indexed evidence, and seek uses the source-native PTS/timebase contract rather than hover offset arithmetic.
- [ ] T6c AI Search and result inspection: tests assert UI submits the shared `DiscoveryRequest`, renders candidate evidence and availability separately, and cannot invent interval bounds from a point result.
- [ ] T6d Collections: tests assert collection membership references stable opaque candidate/source identities, preserves duplicate occurrences as distinct, and does not mutate source or index records.
- [ ] T6e Index Manager and Settings: tests assert generation/space and index availability states are visible, missing storage is `UNAVAILABLE` rather than deletion, and settings cannot silently change an immutable generation.
- [ ] For each UI deliverable, add keyboard/focus and non-color status assertions. After framework selection, record actual test file names and verification command in the authorized task brief; do not fabricate them in this plan.

Acceptance: T6a–T6e pass independently against the frozen shared contract; source detachment preserves index evidence; preview absence explicit; immutable original media; no cloud image compression.

Rollback: disable playback only; retain indexed evidence and old source/config-bound cache.

---

### Task 7: Search intelligence frontier (separate deliverables)

**Files:** First inspect `query_modality.py`, `query_analysis_authorization.py` and existing term dictionaries; add no alias module if current canonical seam fits.

**Interfaces:**
- Consumes: original query and shared local retrieval. T7a is deterministic and offline; T7b evaluates query fan-out/dedup/fusion; T7c is optional external orchestration. No T7c dependency may block T7a/T7b local operation.
- Produces: bounded complementary queries, preserved constraints/original query, per-query score provenance and explicit abstention/availability.

- [ ] Add failing tests for Unicode/accent/case, curated Turkish variants, ambiguous “arabesk”, unknown open-vocabulary language, and constraint preservation.
- [ ] Verify existing behavior before adding code.
- [ ] T7a deterministic terminology: implement only missing text lookup normalization and curated alias behavior; keep canonical terminology unchanged. Acceptance: accent/case/Unicode normalization is deterministic, ambiguous terms preserve the original query and expose ambiguity, unknown terms remain searchable, and no network/credential is needed.
- [ ] T7b multi-query retrieval and fusion: compare bounded query fan-out/dedup/fusion candidates (RRF is one candidate) to the single-query baseline on valid authorized judgments. Acceptance: exact input query set, dedup identity, stable ordering, per-query raw score provenance, and abstention are asserted; no score is represented as a probability.
- [ ] T7c optional external AI orchestration: only implement through supported adapter after SDK/account/terms and privacy review are verified at the authorized base. Acceptance: strict query/output bounds, original constraints preserved, unavailable/provider failure returns to T7a local query, and no credentials or private source locators enter provider payloads. Provider activity must be covered by explicit block authority.
- [ ] Run query-envelope, alias, ambiguity, bounded expansion, no-provider fallback and retrieval tests.

Acceptance: T7a and T7b remain useful offline without credentials/network; T7c is optional and fail-closed. No silent broadening or mixed spaces.

Rollback: disable query expansion and use original local query.

## R1 Shared Contract, Capability Map and Acceptance Matrix

This section binds T1–T7 and resolves ADR-004 F01–F07. Existing source names above are verified seams. New function/type names below are proposed contract names, not claims that they exist today. Keep them in `src/vip_fvs/multi_source_retrieval.py` if that verified seam can own the contract; add a module only if implementation proves the existing seam cannot represent it. CLI, MCP and desktop must call this same service, not implement three independent wrappers around `retrieve_multi_source`.

**Proposed shared signature:** `discover(request: DiscoveryRequest, *, index_root, manifest, runtime, semantic_space, engine) -> DiscoveryResult`. `DiscoveryRequest` carries `query: str`, `limit: int`, `filters` (validated metadata field/value pairs), and `temporal_mode: "point" | "interval"`. `DiscoveryResult` carries ordered `candidates`, per-domain `availability`, and non-sensitive `warnings`. A candidate carries opaque `candidate_ref`, optional verified occurrence/revision refs, generation and semantic-space IDs, rank, raw score plus score kind, `evidence_class`, and temporal evidence. Availability is an explicit status/detail pair for index, source, preview, pose evidence and optional provider. Evidence is typed by kind and status; `MATCHED` remains candidate evidence. All refs exposed outside the process are opaque policy-controlled values resolved locally. No internal paths, hashes or locators are part of these contracts.

The service adapts existing `MultiSourceRetrievalResult` and candidate types; it must preserve their canonical fields and add no duplicate provenance authority. The CLI, MCP and desktop adapters only translate transport inputs/outputs and must not own retrieval, compatibility checks, temporal derivation or identity. Filters are applied against validated indexed metadata before ranking; unsupported filter names/values are rejected explicitly, never silently ignored. Interval mode returns an interval only when both native boundaries are supported; otherwise candidate stays a point with interval availability `UNAVAILABLE`.

### Product capability destination

| Capability | Future owner |
|---|---|
| Similar-video and similar-moment retrieval | T2c (new subtask of retrieval after T1); same shared contract and bounded limits |
| Metadata filtering | T2d (new subtask); validated field vocabulary, filter-before-rank behavior |
| Source and temporal evidence detail | T1/T2 shared result plus T2b intervals and T3 candidate detail |
| Preview and pose-evidence access | T6a/T6b preview access; T5 pose provenance and versioned evidence, surfaced by T6c |
| Inventory and index status | T0 eligibility state, surfaced and managed through T6e |
| Collections | T6d |

T2c acceptance: positive/negative synthetic fixtures assert similar-video grouping uses verified occurrence/revision identity, similar-moment results retain native PTS/timebase/stream evidence, and point-only evidence is never promoted to an interval. T2d acceptance: tests assert recognized filters constrain candidates before top-k, unsupported filters return a typed validation error, and missing metadata is distinct from no match. Both use the shared service; they do not add a parallel search engine.

### Named acceptance tests and verification

These are proposed test names to add within the listed existing test modules; where a new module is mentioned above, create it only after confirming package/test discovery at the authorized base. Test names are not represented as already present.

| Deliverable | Required test names and meaningful assertions | Verification |
|---|---|---|
| T1 shared service | `test_discover_uses_schema_qualified_attestation`; `test_discover_refuses_space_or_manifest_mismatch`; `test_discover_preserves_candidate_provenance`; `test_discover_does_not_index_or_decode`. Assert incompatible schemas fail closed, IDs/PTS/timebase/stream/evidence survive, and index rows/source decode count do not change. | `python -m pytest tests/vip_fvs/unit/test_multi_source_attribution.py tests/vip_fvs/integration/test_multi_source_retrieval.py experiments/persistent_local_index/tests/test_search.py -q` |
| T2 CLI/availability | `test_query_multi_reports_point_candidate`; `test_query_multi_separates_missing_source_index_preview`; `test_query_multi_runs_without_gui_or_provider`. Assert point kind, availability states and backward-compatible JSON fields. | Existing Task 2 command; include `tests/vip_fvs/integration/test_multi_source_cli.py` only after confirming that path exists at implementation base. |
| T2b intervals | `test_interval_requires_two_native_boundaries`; `test_interval_refuses_ambiguous_occurrence_or_stream`; `test_point_remains_point_without_interval_evidence`. Assert both boundaries bind PTS, rational timebase, revision, occurrence and stream. | Add to verified temporal/attribution test modules after inspecting their fixtures; focused `python -m pytest <verified test paths> -q`. |
| T2c similar retrieval | `test_similar_video_groups_verified_occurrences`; `test_similar_moment_retains_native_time`; `test_similar_results_obey_limit`. Assert duplicate content remains distinct occurrences and limit applies after expansion. | Focused verified retrieval/attribution modules plus the regression command in T1. |
| T2d metadata filters | `test_metadata_filters_apply_before_top_k`; `test_unknown_metadata_filter_is_rejected`; `test_missing_filter_metadata_is_not_no_match`. Assert filtering changes eligible set before limit and unsupported input is explicit. | Focused verified retrieval modules plus T1 regression command. |
| T3 MCP | `test_mcp_search_delegates_to_discover`; `test_mcp_refs_are_opaque`; `test_mcp_rejects_unknown_ref`; `test_mcp_bounds_after_occurrence_expansion`. Assert transport never returns paths/hashes and uses same candidates/availability. | `python -m pytest tests/vip_mcp -q` only after confirmed test path and SDK; official local protocol smoke command selected from the verified SDK docs at implementation time. |
| T4 quality protocol | `test_protocol_freezes_decision_rule_before_measurement`; `test_inconclusive_evidence_selects_no_winner`. Assert metric, denominator, minimum meaningful improvement rationale, resource ceilings, comparison and inconclusive rule are timestamped before outcomes. | Protocol audit/check command to be specified in the authorized evaluation brief; no source/model command is authorized by this plan. |
| T5 representation/lifecycle | `test_eg2_reuse_requires_provenance`; `test_new_profile_uses_new_generation`; `test_pose_evidence_keeps_provenance_separate`; `test_interrupted_generation_preserves_previous`. | Existing model-space/storage/lifecycle regression command in Task 5. |
| T6a–e visual | `test_preview_cache_binds_revision_and_config`; `test_detached_source_preserves_indexed_evidence`; `test_search_view_renders_shared_evidence`; `test_collection_keeps_duplicate_occurrences_distinct`; `test_settings_do_not_mutate_generation`; keyboard/focus assertions for each interactive surface. | UI framework and test runner are `UNRESOLVED` pending authorized implementation-base inspection; freeze exact file paths and command in the block task brief before coding. |
| T7a–c search intelligence | `test_alias_normalization_is_deterministic`; `test_ambiguous_alias_preserves_original_query`; `test_fusion_retains_per_query_scores`; `test_ai_failure_falls_back_to_local_query`; `test_expansion_preserves_constraints_and_bounds`. | Existing query-envelope/authorization test modules after verifying exact paths; T7c provider smoke only if included in explicit block authority. |

All future verification commands must be run only within their authorized implementation block. `EXPECTED PASS` refers to those future tests and is a plan criterion, not a result from Phase 1. The current plan author did not run them.

## Integration and Resource Ownership

- Root integrator owns result/query contracts, semantic-space compatibility, source/evidence semantics and integration.
- Dependency gates, not task numbers, determine scheduling. T1 needs Task 0 and the shared interface freeze. T4 protocol design and the evidence-reconciliation/compatibility portion of T5 can proceed without waiting for MCP; profile selection and indexing/recomputation depend on T4 evidence and explicit block authority. T3 point retrieval follows T1/T2 and must not wait for T2b. T2b is evidence-dependent and does not block initial MCP. T2c/T2d use the T1 service contract. T7a may follow T1 and must not wait for T6; T7b follows T7a or uses independently bounded query inputs; T7c remains optional and never blocks direct local search. T6a–e can proceed on stable shared result/source/timebase contracts, with dependencies only among cache/playback/search surfaces where needed. No parallel writers on manifest, model-space, lockfile, runtime/MCP config.
- Follow current project rolling-frontier/resource policy, with one writer per domain and admitted HEAVY_CPU/FFmpeg usage. No heavy processing during this planning phase.
- Each worker gets exact base, file ownership, interface, tests, prohibited actions and receipt contract. Root integrates only evidence bound to exact candidate SHA.
- Future worktrees use supported isolated worktree operation. This packet creates none.

## Rollback and Delivery Boundaries

- Query/MCP failure does not disable direct local search.
- MCP v1 is read-only; its failure never authorizes filesystem/provider/write fallback.
- New profile means new generation, not destructive replacement.
- Missing source/cache remains availability state, not cleanup instruction.
- Weak quality evidence retains current version and marks comparison inconclusive.
- Source/index mismatch refuses; interrupted indexing resumes only from verified committed state.
- Implementation, model/runtime/dependency, real-media evaluation, account/provider, deployment, canonical merge and Gate activity each require their separate authority.

## Plan Self-Review / Six-Cycle Closure

- **Intent:** covers AI-first moment discovery, local fallback, shared core, independent MCP, desktop and versioned indexing; defers edit/export while preserving history.
- **Alternatives:** favors canonical shared core over independent GUI/MCP search engines, cloud-only search, MCP-only product, or whole Video Hub replacement.
- **Causality:** pinned source claims are remote-verified; dirty local evidence stays labeled; runtime and quality are not inferred from source code.
- **Execution:** existing-index headless search precedes GUI; profile evidence is not a prerequisite for eligible existing index.
- **Adversarial review:** tests model-space mismatch, missing IDs/source/cache/provider, VFR timing, stale manifests, MCP authority, ambiguity, cancellation and disk detachment.
- **Closure:** exact future baseline and separate permissions are prerequisites; product remains unimplemented and Phase 1 remains planning-only pending Architect disposition/publication.

