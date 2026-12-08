# P4 Video Reference Route and Session Provenance Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` task-by-task. Follow the repository's execution-first parallel orchestration and exclusive path ownership; do not use the stock `subagent-driven-development` inner-task reviewer loop. Apply brainstorming and six-cycle refinement proportionately to any significant design change, with TDD for behavior changes. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add consistent, disabled-by-default `VIDEO_REFERENCE → VIDEO_WINDOW` search to CLI, MCP, and Bridge through the existing P3 service, with bounded session provenance on MCP/Bridge.

**Architecture:** One synthetic-only startup loader verifies an independently supplied bootstrap registry commitment and creates the complete immutable `VideoReferenceServingContext`; it does not provision entries or enable normal product startup. Each adapter calls only `vip_fvs.video_serving.search_by_video_reference(context, reference_id, top_k)`. MCP and Bridge retain bounded server-owned in-memory provenance; CLI remains stateless. No P3 scorer, persistence, admission, or reference-consumption behavior changes.

**Tech Stack:** Python 3, dataclasses and monotonic clock, existing `vip_fvs` handlers/adapters, pytest, synthetic fixtures only; no new dependency.

**Spec:** `docs/superpowers/specs/2026-12-08-vip-wp-nt5-p4-video-route-and-session-design.md` (blob `cb7ccba02b4c4383be3578c613b7bef056a6f809` at accepted design commit `085de608cf22b58057d6a9eb38d8c273c2402f1f`); D135 binding decisions are recorded in `docs/agent-runs/2026-12-08-p4-video-implementation-plan/D135-BINDING-ADDENDUM.md`.

## Global Constraints

- Public names are CLI `search-by-video`, MCP/Bridge `search_by_video`, and internal P3 `search_by_video_reference`; existing text `search_video` and CLI `query-video` remain unchanged; add no public aliases.
- This is P4 adapter/session provenance only. Do not modify P3 scoring, persistence, admission, or reference consumption. Escalate any necessary shared-core change as a separately adjudicated scope delta.
- Bootstrap authority is synthetic-only and independently anchored; it supplies the expected registry commitment. A loader verifies that commitment and constructs the complete immutable P3 context. Fixtures are provisioned, never dynamically client registered, and no trust comes from the same mutable config.
- Normal product startup remains disabled pending separately approved operational provisioning. Do not register real references or add a general registration API, production credentials, or external trust infrastructure.
- MCP/Bridge use bounded ephemeral server-owned history: 1,024 candidate records per session, 4 MiB canonical serialized history per session, and 30 minutes monotonic retention. Do not evict history and silently rebind. Expiry, overflow, repeated retrieval, cross-modality collision, and history loss preserve ambiguity or abstain; distinguish `AMBIGUOUS` from `NOT_OBSERVED`.
- Session identity is established by the adapter instance lifecycle, never by a request ID or tool/operation argument. The supported MCP deployment is one newly constructed server and one stdio transport peer per server instance: create a fresh server-generated opaque key and history store during server construction, then bind search and inspection handlers to it. A reconnect creates a new server/stdio instance, key, and empty history; reset or loss yields `NOT_OBSERVED`, with no cross-instance recovery. Do not infer identity from `_request_context` unless a future transport contract proves it is trusted and session-scoped. If MCP is multiplexed or serves multiple peers without trusted per-session transport identity, fail closed for history-dependent provenance/inspection rather than sharing history. Bridge history is scoped to one `BridgeServer` per JSONL stream/client instance, with a fresh key/store on construction or reconnect. Future/multiplexed Bridge transports require trusted transport-provided per-session identity or must fail closed. Never use request IDs, process-global history, or client-supplied identifiers.
- Use one bounded server-owned video provenance store per adapter instance and project retained records into the existing candidate-keyed `session_retrieval_history` consumed by `build_visual_evidence_tool` / `_retrieval_evidence_block`; do not create a second authoritative store. Key the projection by `window_fingerprint`. Retain the resolver's exact-match fields: `generation_id`, `index_revision_id`, `video_space_id`, `profile_fingerprint`, `window_fingerprint`, `source_revision_id`, and `occurrence_id` or bounded `occurrence_bindings`; also retain `original_query`, `rank`, available retrieval scores/ranks, receipt/artifact digest metadata, and query modality/reference attribution when available. Copy only bounded scalar/sequence P3 metadata. Exclude embeddings, image bytes, filesystem paths, credentials, and trust secrets. Project `MATCHED` only for a unique complete identity; duplicate/conflicting/cross-modality bindings project `retrieval_history_status="AMBIGUOUS"`. Unknown identity, expiry, reconnect, history loss, or cross-session lookup provides no mapping entry so the existing resolver reports `NOT_OBSERVED` (unknown candidates retain its existing refusal). Never fall back to another session. `mcp_tools.py`, `mcp_server.py`, and `bridge.py` own the adapter projection and lifecycle. Keep `visual_rag_evidence.py` as the consuming resolver contract; if P3/WP-NT3 changes are required, stop and escalate rather than expand scope.
- Retain only reconciliation, query attribution, rank, and receipt data. Do not retain raw embeddings, image bytes, filesystem paths, or duplicated trust secrets. History is not authority for current candidate resolution, disclosure, or persisted admission.
- When disabled, CLI command remains discoverable and returns canonical unavailable. MCP/Bridge hide the capability and reject direct calls with their established unknown-tool/operation response.
- Preserve source-native temporal attribution and semantic parity for order, identity, attribution, provenance, failure category, and artifact digest; JSON need not be byte-identical across transports.
- Tests are synthetic/model-free and establish adapter contracts only. They do not establish real inference, real-reference authorization, production serving, or retrieval usefulness.

## Review Focus

- A registry commitment copied from a mutable config is not independent authority; a tampered commitment or entry must fail before context construction or reference I/O. Test in Task 1.
- Session overflow, expiry, repeated retrieval, modality collision, or ambiguous identity must never silently attach a different search’s provenance. Test in Task 2.
- Caller-supplied candidate identity or stale session history must not grant `MATCHED` retrieval provenance or disclosure authority. Test in Task 2 and Task 6.
- Disabled discovery and direct-call behavior must match across the three adapters without revealing configuration details. Test in Tasks 3–5.
- Adapter changes can accidentally alter text search, POINT behavior, candidate order, or native PTS/timebase. Pin compatibility and semantic parity in Tasks 3–7.

---

## File Map

- Create `src/vip_fvs/video_reference_context.py`: synthetic-only bootstrap authority and loader for the complete immutable P3 context; disabled-by-default startup result.
- Create `src/vip_fvs/video_reference_session.py`: bounded ephemeral per-instance provenance records, server-generated opaque session key, resolver projection, and explicit lookup outcomes; no media or path storage.
- Modify `src/vip_fvs/mcp_tools.py`: add a P3-delegating video-reference handler, record into the bounded instance store, project to the existing visual-evidence resolver mapping, and bind inspection to that same store.
- Modify `src/vip_fvs/mcp_server.py`: conditional tool registration, established unknown-tool behavior, and one server-generated session key/store for the single-peer stdio instance. Fail closed for future multiplexed transport without trusted per-session identity. Keep `search_video` untouched.
- Modify `src/vip_fvs/bridge.py`: conditional operation discovery/dispatch, one server-generated session key/store per `BridgeServer` JSONL stream/client instance, same resolver projection, and established unknown-operation behavior. New instance after reconnect starts empty; fail closed for multiplexing without trusted session identity.
- Modify `src/vip_fvs/cli.py`: discoverable `search-by-video`, stateless dispatch through P3 when enabled and canonical unavailable response when disabled; keep `query-video` unchanged.
- Create `tests/vip_fvs/unit/test_video_reference_context.py` and `tests/vip_fvs/unit/test_video_reference_session.py`.
- Create `tests/vip_fvs/integration/test_video_reference_adapters.py` and `tests/vip_fvs/integration/test_video_reference_compatibility.py`; extend existing focused adapter tests only where the assertion belongs to their current harness.

## Task 1: Build a separately anchored synthetic-only context loader

**Files:**
- Create: `src/vip_fvs/video_reference_context.py`
- Create: `tests/vip_fvs/unit/test_video_reference_context.py`
- Read-only contract references: `src/vip_fvs/video_serving.py::VideoReferenceServingContext`, `src/vip_fvs/video_serving.py::search_by_video_reference`, `src/vip_fvs/reference_admission.py::ServerReferenceRegistry`, `src/vip_fvs/reference_admission.py::compute_registry_snapshot_sha256`

**Interfaces:**
- Produces `SyntheticVideoReferenceBootstrapAuthority(expected_registry_snapshot_sha256: str)` as a frozen dataclass; authority is injected by the test/bootstrap caller and is not read from the registry config.
- Produces `load_synthetic_video_reference_context(config_path: str | Path, *, authority: SyntheticVideoReferenceBootstrapAuthority) -> VideoReferenceServingContext | None`. Return `None` when disabled; reject malformed or mismatched enabled inputs before context return.
- Loader constructs a complete frozen P3 context with registry, checked synthetic runtime/profile, startup context, exact video build spec, index root, and expected admission receipt digest. Validate target generation/revision/space against the build spec and startup binding. Require each provisioned fixture entry to be `VIDEO_REFERENCE`, `ACTIVE`, `synthetic_only=True`, and `authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT"`; enforce existing no-follow/root checks.

- [ ] **Step 1: Write failing tests** for disabled config returning `None`; valid fixture context type and complete binding; registry commitment mismatch; config-provided commitment differing from injected authority; wrong modality/lifecycle/scope; incomplete target/runtime binding; and no-follow refusal.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/unit/test_video_reference_context.py -q`; expected: failures because the loader/types do not exist.
- [ ] **Step 3: Implement** only the frozen authority type and loader. Parse a closed schema; compare computed registry digest with the independently injected authority commitment; do not create entries or mutate the config.
- [ ] **Step 4: Re-run** the focused unit file; expected: all context construction/refusal tests pass without model or external service use.

## Task 2: Add bounded ephemeral session provenance

**Files:**
- Create: `src/vip_fvs/video_reference_session.py`
- Create: `tests/vip_fvs/unit/test_video_reference_session.py`
- Test constants: max 1,024 candidate records/session; max 4 MiB canonical serialized history/session; 30-minute monotonic retention.

**Interfaces:**
- `VideoReferenceSessionHistory(clock: Callable[[], float] = time.monotonic)` owns one opaque server-generated key per adapter instance and exposes `record_search(session_key, modality, result)`, `resolve(session_key, candidate_identity)`, and `resolver_projection(session_key)`. The key is created at server/Bridge construction and is never accepted in requests; request IDs are receipt metadata only. MCP search and inspection share the single-peer stdio instance store; Bridge search and inspection share the `BridgeServer` stream/client store. Reconnect/new instance creates an empty store. If distinct peers cannot be distinguished by trusted transport identity, history-dependent calls fail closed.
- Lookup states are exactly `MATCHED`, `AMBIGUOUS`, and `NOT_OBSERVED`. The record contains only stable candidate reconciliation identity, query attribution, rank and receipt data needed for matching; reject/omit raw vectors, image payloads, paths, and secrets.
- `resolver_projection` is a bounded read-only view of that same store, keyed by `window_fingerprint` as required by `_retrieval_evidence_block`. A matched mapping includes `generation_id`, `index_revision_id`, `video_space_id`, `profile_fingerprint`, `window_fingerprint`, and source revision/occurrence identity (direct fields or `occurrence_bindings`), plus original query, rank, available scores/ranks, receipt/artifact digest metadata, and available query modality/reference attribution. Ambiguous records project only `retrieval_history_status="AMBIGUOUS"`; unknown, expired, lost, or foreign-session identities project no entry (`NOT_OBSERVED`), never a cross-session fallback. Missing required identity fields cannot yield `MATCHED`.
- Enforce byte/count/lifetime limits without eviction or silent rebinding. An over-limit or repeated/colliding record remains ambiguous/abstaining until it expires; never replace it with a different provenance record.

- [ ] **Step 1: Write failing tests** for exact match; two isolated MCP and Bridge session keys; reconnect/new-instance empty history; missing trusted identity on a multiplexed transport failing closed; monotonic expiry at 1,800 seconds; 1,024-record limit; canonical 4 MiB limit; repeated retrieval of an identical identity; same identity across modalities; conflicting provenance; required resolver projection fields; missing-field abstention; and no raw embedding/image/path/secret retention.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/unit/test_video_reference_session.py -q`; expected: missing module/API failures.
- [ ] **Step 3: Implement** immutable bounded records and explicit status outcomes. Count canonical serialized bytes, use only the injected monotonic clock, and preserve ambiguity when a binding cannot be uniquely reconciled.
- [ ] **Step 4: Re-run** the focused unit file; expected: all bounds, expiry, collision, and abstention tests pass.

## Task 3: Wire the MCP video-reference route

**Files:**
- Modify: `src/vip_fvs/mcp_tools.py`
- Modify: `src/vip_fvs/mcp_server.py`
- Create/extend: `tests/vip_fvs/integration/test_video_reference_adapters.py`
- Compatibility tests: `tests/vip_fvs/integration/test_reference_interfaces.py`, `tests/vip_fvs/integration/test_mcp_shared_parity.py`

**Interfaces:**
- Add `build_search_by_video_reference_tool(context: VideoReferenceServingContext, *, session_history: VideoReferenceSessionHistory, session_key: str, resolver_history: dict[str, dict[str, object]]) -> Callable[..., dict[str, object]]` (or an equivalent single-store adapter preserving these contracts).
- Tool input is exactly `reference_id` and bounded `top_k`; delegate to `search_by_video_reference(context, reference_id, top_k)`, record returned candidate/query attribution under the server-generated instance key, and update the existing resolver projection from this same canonical history. Do not accept trust, session identity, candidate identity, or provenance fields from the client.
- Construct the key/store once per supported single-peer stdio server instance; `_request_context` is currently ignored and is not an identity source. Search and `inspect_visual_evidence` share this store. A reconnect creates a new empty store. If a future transport multiplexes peers without trusted per-session identity, fail closed rather than merge histories.
- Register public MCP tool `search_by_video` only when the injected complete context is enabled. Disabled state hides it from `list_tools`; direct invocation returns the existing unknown-tool error. Preserve existing text `search_video` and POINT tools byte-for-byte in name and arguments.

- [ ] **Step 1: Write failing MCP tests** for disabled discovery/direct call, enabled exact arguments and P3 delegation, search then `inspect_visual_evidence` success in one session, two independently constructed MCP sessions remaining isolated, reconnect/new-server empty history, missing trusted identity on a simulated multiplexed transport abstaining, invalid top-K error projection, and no client-supplied session/root/vector/runtime/commitment fields.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q -k mcp`; expected: failures for absent tool/capability behavior.
- [ ] **Step 3: Implement** conditional registration and handler injection. Keep established error serialization and never explain private startup failure causes.
- [ ] **Step 4: Run** the MCP-focused tests plus `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_mcp_shared_parity.py -q`; expected: new route passes and old text/POINT contracts remain unchanged.

## Task 4: Wire the Bridge video-reference route

**Files:**
- Modify: `src/vip_fvs/bridge.py`
- Extend: `tests/vip_fvs/integration/test_video_reference_adapters.py`
- Compatibility tests: `tests/vip_fvs/integration/test_visual_rag_interfaces.py`, `tests/vip_fvs/integration/test_desktop_shared_retrieval.py`

**Interfaces:**
- Add public Bridge operation `search_by_video` with allowed fields exactly `{"reference_id", "top_k"}`; dispatch to the same P3 service context and `VideoReferenceSessionHistory` policy used by MCP. Bind one server-generated key/store to each `BridgeServer` JSONL stream/client instance and pass the same projection to `inspect_visual_evidence`; a new instance after reconnect starts empty.
- Disabled state omits the operation from discovery and preserves the existing unknown-operation error for direct calls. Do not change `search_video`, POINT routes, JSONL framing, or legacy preview operations.

- [ ] **Step 1: Write failing Bridge tests** for disabled discovery/direct-call response, enabled P3 delegation, search then inspection success, two Bridge instances/clients remaining isolated, reconnect/new-instance empty history, unknown/extra fields, repeated/cross-modality provenance collision, and preservation of established JSONL framing.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q -k bridge`; expected: route/discovery failures.
- [ ] **Step 3: Implement** closed-map conditional discovery/dispatch and server-owned history wiring. Do not broaden operation names or fields.
- [ ] **Step 4: Run** focused Bridge tests and `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_visual_rag_interfaces.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py -q`; expected: enabled/disabled route semantics pass and existing bridge behaviors remain stable.

## Task 5: Add the stateless CLI route

**Files:**
- Modify: `src/vip_fvs/cli.py`
- Extend: `tests/vip_fvs/integration/test_video_reference_adapters.py`
- Compatibility tests: `tests/vip_fvs/integration/test_reference_interfaces.py`, `tests/vip_fvs/integration/test_desktop_shared_retrieval.py`

**Interfaces:**
- Add the discoverable CLI command `search-by-video` with only `--reference-id` and bounded `--top-k` request inputs plus the established config/bootstrap injection seam. The disabled guard emits canonical JSON `status="UNAVAILABLE", error_code="VIDEO_REFERENCE_DISABLED"` before any reference I/O, encoding, or scoring.
- Enabled command calls `search_by_video_reference` through the verified context loader. CLI remains stateless and must not claim `MATCHED` provenance from an earlier invocation; if no same-invocation evidence is available, report retrieval provenance as `NOT_OBSERVED`.
- Preserve CLI `query-video` names, arguments, result shape, and behavior.

- [ ] **Step 1: Write failing tests** for parser/help visibility while disabled; canonical unavailable response and zero service/reference calls; enabled P3 delegation; no history claim; and `query-video` compatibility.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q -k cli`; expected: missing command/guard failures.
- [ ] **Step 3: Implement** the parser entry and stateless dispatch. Use the existing command error envelope and leave `query-video` dispatch untouched.
- [ ] **Step 4: Run** CLI-focused tests and `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py -q`; expected: canonical disabled behavior and legacy command behavior pass.

## Task 6: Verify provenance resolution and failure behavior across session routes

**Files:**
- Extend: `tests/vip_fvs/integration/test_video_reference_adapters.py`
- Extend if necessary: `tests/vip_fvs/unit/test_video_reference_session.py`
- Existing contract references: `src/vip_fvs/visual_rag_evidence.py::_retrieval_evidence_block`, `src/vip_fvs/visual_rag_evidence.py::inspect_visual_evidence`, and `src/vip_fvs/mcp_tools.py::build_visual_evidence_tool`

**Interfaces:**
- MCP and Bridge search and inspection share one per-instance canonical store. Its projection is keyed by `window_fingerprint` and supplies the exact fields currently checked by `_retrieval_evidence_block`: generation, index revision, video space, profile/window fingerprints, source revision/occurrence identity, plus original query/rank/available scores and receipt metadata. A client candidate cannot create or override retained provenance. Existing P3 inspection remains a separate explicit operation.
- Preserve `AMBIGUOUS` versus `NOT_OBSERVED`; valid independently resolved artifact output may carry `NOT_OBSERVED`, while unknown candidate identity follows the existing refusal.
- For a returned video candidate, projection-to-inspection must demonstrate `MATCHED` only when all full-identity fields agree. Unknown/expired/lost/cross-session identity has no projected entry and is `NOT_OBSERVED` (or existing unknown-candidate refusal); ambiguity remains `AMBIGUOUS`. Never fall back to another instance's history.

- [ ] **Step 1: Write failing adapter-level tests** for synthetic end-to-end MCP search-by-video then `inspect_visual_evidence` success with matched provenance, the same Bridge path, two MCP sessions and two Bridge instances remaining isolated, reconnect reset, absent trusted session identity failing closed, unknown candidate refusal, expired/lost history, selection from another session, stale target generation, duplicate retrieval, cross-modality collision, and caller-forged candidate provenance. Assert no false `MATCHED`, no partial untrusted hits, and no image disclosure from history alone.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q -k 'history or provenance or ambiguity'`; expected: failures where adapter history is not yet bounded/resolved.
- [ ] **Step 3: Implement** only P4 adapter/session glue needed for exact history resolution; if correctness requires P3 core change, stop and escalate as a new design decision.
- [ ] **Step 4: Re-run** the focused tests; expected: missing/mismatched history abstains and ambiguous bindings remain explicit.

## Task 7: Establish normalized semantic parity and compatibility

**Files:**
- Create: `tests/vip_fvs/integration/test_video_reference_compatibility.py`
- Extend: `tests/vip_fvs/integration/test_video_reference_adapters.py`
- Existing baselines: `tests/vip_fvs/integration/test_video_reference_retrieval.py`, `tests/vip_fvs/integration/test_mcp_shared_parity.py`, `tests/vip_fvs/integration/test_desktop_shared_retrieval.py`

**Interfaces:**
- Compare normalized semantic envelopes across CLI/MCP/Bridge: candidate order and identity; query and candidate provenance separation; source identity and occurrence; stream index; integer half-open PTS interval and rational timebase; rank; receipt/artifact digest; error category; ambiguity/abstention status.
- Exclude transport-only image packaging from JSON identity; where image bytes are returned by existing explicit inspection, compare artifact digest. Do not add eager image disclosure to search.

- [ ] **Step 1: Write failing compatibility tests** covering disabled state, one synthetic successful search, invalid ID/top-K, P3 refusal projection, semantic parity, unchanged `search_video` and `query-video`, and unchanged POINT route.
- [ ] **Step 2: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_video_reference_compatibility.py -q`; expected: new parity tests fail until all adapter envelopes align.
- [ ] **Step 3: Make only adapter-level projection fixes** and add no public aliases or P3 algorithm changes.
- [ ] **Step 4: Run** `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/integration/test_video_reference_adapters.py -q`; expected: normalized semantic parity and specified legacy compatibility pass.

## Task 8: Run final scoped regression and document evidence boundary

**Files:**
- Modify only adapter/session/context files already named above and their focused tests.
- Receipt: `docs/agent-runs/2026-12-08-p4-video-implementation/RECEIPT.md` (create only during separately authorized implementation execution).

- [ ] **Step 1: Run focused unit and adapter suites**: `PYTHONPATH=src:experiments pytest tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/unit/test_video_reference_session.py tests/vip_fvs/integration/test_video_reference_adapters.py tests/vip_fvs/integration/test_video_reference_compatibility.py -q`; expected: all pass.
- [ ] **Step 2: Run legacy contract tests**: `PYTHONPATH=src:experiments pytest tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_visual_rag_interfaces.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py tests/vip_fvs/integration/test_video_reference_retrieval.py -q`; expected: all pass.
- [ ] **Step 3: Review diff and receipt** for exact public names, no trust/P3 core changes, no raw sensitive session material, and explicit synthetic-only evidence limits. State real references, real model execution, production provisioning, and external trust remain `NOT_OBSERVED`.

## Dependency-safe parallelism

Tasks 1 and 2 have distinct files and can be implemented independently after their API shapes are accepted. Tasks 3, 4, and 5 depend on the context loader and session API; once those are stable, adapter files have separate ownership and may proceed concurrently. Task 6 needs MCP and Bridge history integration; Task 7 needs all three adapters. Task 8 is serial final verification. Do not overlap edits to `mcp_tools.py` or shared test files; if parallel implementation is used, assign exclusive test-file slices or serialize those tasks.

## Self-review

- **Coverage:** Startup binding/commitment and synthetic-only state are Task 1; bounds/collisions/expiry, opaque instance keys, resolver projection, reconnect, and unavailable-identity semantics are Task 2; route names, enabled/disabled behavior, same-store inspection wiring, session isolation, and old-route compatibility are Tasks 3–5; full-identity visual resolution/failure semantics are Task 6; parity and source-native attribution are Task 7; regression/evidence boundary are Task 8.
- **Granularity:** Each task starts with named failing tests, a focused command, a bounded implementation, and a passing command. Shared interfaces are defined before dependent adapter tasks. No source implementation is included in this plan.
- **Type consistency:** Loader returns `VideoReferenceServingContext | None`; adapter builder consumes that context and its instance history key/store; `resolve` returns one of the three named outcomes plus optional immutable attribution, while `resolver_projection` supplies the candidate-keyed shape already consumed by visual inspection. Adapters call the existing `search_by_video_reference(context, reference_id, top_k)` signature.
- **Review focus:** All five high-risk classes in the header have an owning test task. Session state never becomes authority for current resolution, disclosure, or persisted admission.
- **Proportion:** The plan records only decisions an implementer needs beyond the design; it does not duplicate P3 scorer or admission algorithms.
