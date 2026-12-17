# VIP-FIN-26 A21 Route C contract amendment

**Disposition:** RUL-197 and VIP-RUL-205 bounded A21-C2 amendment. It sets the Personal Local Route C proposal and implementation boundary; it does not authorize real-source/model/provider execution. Prepared in native A21 thread `01a283dc-f0d4-76c3-ad85-fd1f83a30b25` on branch `codex/vipfin26-a21-20261217`, based on `f0f2238a063a93f9da214907b0abcf28aef00896`.

## Contract decision

For a declared library context, this route uses one producer and one index format: the existing persistent Personal Local video-window producer, followed by the existing verified Personal Local snapshot publisher and snapshot search session. It does not convert an A11 semantic index, run A11 and Personal Local side by side, inherit authorization across routes, or compare their scores.

One library context has a pinned route (`PERSONAL_LOCAL_VIDEO_WINDOW`), source set, source revisions and digests, processing profile, and resulting snapshot identity. Changing route or source scope creates a new preview and requires fresh consent. Repeated decode/embed/index work is expected when a source is processed by this route; its cost is disclosed in preview. The CLI cannot claim that an A11 build is reused.

**Resolved bounded extension:** the existing `PersonalLocalConsentRecord`, `run_personal_local_video_workflow`, and build-window encoder seam remain the producer authority. A pinned batch grant binds the immutable proposal and member previews, and derives one existing delegated consent per distinct attempt using `create_delegated`; the workflow still validates each derived consent and its attempt. The producer callback reports only actual STARTED, WINDOW_COMPLETED, and terminal observations. Recovery reuses independently verified successful member receipts and safely restarts an interrupted source under a fresh attempt covered by the same unchanged grant; it does not claim mid-source continuation. The generated test runtime seam is private and type-checked, while ordinary execution retains the controlled runtime loader. No real source, model/provider, or operational execution is authorized.

## Existing entry points and contract boundary

| Stage | Existing entry point | Established behavior | Missing transition for this route |
|---|---|---|---|
| Literal source proposal | `vip_fvs.cli source-select` in `src/vip_fvs/cli.py`; source binding in `src/vip_fvs/source_adapter.py` | Records literal root/relative locator pairs. It expressly does not inspect them. Inventory binding can preserve revision, content/source digests, selected stream, policy reference, custody, and verified occurrence identity. | Folder enumeration and a stable eligible/unsupported/unavailable classification in the A21 operator. |
| Personal Local build | `personal-local-preview`, `personal-local-prepare-authorization`, `personal-local-run` / `personal-local-query` in `src/vip_fvs/cli.py` | Previews one prepared workload, pins consent/authorization to that preview, then runs its bounded build/query flow. | Multi-source scheduling, aggregate cost/coverage preview, resumable folder batch state, and route-bound consent for the complete chosen set. |
| Member verification/publication | `vip_fvs.cli_personal_local_library publish` and `publish_library_snapshot` in `src/vip_fvs/cli_personal_local_library.py` / `personal_local_library_artifacts.py` | Accepts member records and verifies startup, completion, terminal/reservation, temporal and persistent artifact evidence before publishing an immutable snapshot. | A verified bridge from each completed producer attempt to its member-manifest entry is not demonstrated as a folder workflow. No member may be fabricated from an A11 result. |
| Snapshot inspection/preview | `vip_fvs.cli_personal_local_library inspect` / `preview` | Reopens a snapshot by expected digest, verifies membership, compatibility, bounds and retention display. | Folder source coverage and build-cost preview before processing. Snapshot preview is post-publication and is not a substitute. |
| Persistent snapshot query | `vip_fvs.cli_personal_local_library query`; `PersonalLocalLibrarySearchSessionAuthorization` and `open_existing_authorized_library_session` | Requires an existing authorization bound to snapshot digest, exact members, compatibility, state-root identity, and direct-modality identity. Query returns source bindings and source PTS/timebase. | First-use creation/approval of the long-lived search authorization is not an A21 CLI capability. It must remain a separately governed action; no build consent is promoted into query authorization. |
| MCP search | `build_personal_local_library_search_tool` in `src/vip_fvs/mcp_tools.py`, opened from pinned startup arguments in `src/vip_fvs/mcp_server.py` | Query-only session over an already authorized snapshot; returns snapshot/query identity, evidence class, source digest, stream and PTS/timebase. | Enrollment of a newly published snapshot into MCP startup is not an A21 capability and requires the existing startup owner. |

The A11 producer remains `index_multi_source_manifest` in `src/vip_fvs/multi_source_index.py`; it produces a semantic `generation_id`/`space_id` bound to a multi-source manifest. The A12 consumer remains `LibraryMemberRef` and `publish_library_snapshot` in `src/vip_fvs/personal_local_library_snapshot.py` and `personal_local_library_artifacts.py`; it requires Personal Local attempt, startup, workload, reservation, completion, terminal, temporal, and artifact commitments. These contracts are incompatible. This amendment does not reopen that adjudication.

## Minimal operator envelope (proposed, task-local)

This is a CLI workflow envelope, not a new shared API or persisted authorization schema.

1. **Batch proposal:** `library_context_id`; exactly one `route=PERSONAL_LOCAL_VIDEO_WINDOW`; selected folder and explicit selected source set (or explicit all-eligible choice); each source identity plus observed inventory revision; pinned profile; output destination; time, byte, member, cost and retention limits. Freeze a canonical proposal digest. Limits are mandatory and are not silently widened.
2. **Inspect result:** per candidate, `availability` (`ELIGIBLE`, `UNSUPPORTED`, `UNAVAILABLE`, or `UNKNOWN`), source locator for local display, revision and digest when safely observed, occurrence identity state, selected stream state, and a bounded reason code. `UNKNOWN` is not eligible. No source is silently dropped; counts and omitted entries are explicit.
3. **Preview result:** stable digest of exact ordered source set, inventory revision, one route, profile, output destination, limits and retention; eligible/unsupported/unavailable counts; expected coverage and missing entries; estimated bytes, compute/time range and repeated processing declaration. It is an estimate, not a measured build receipt. Any added/removed/rebuilt source, revision, profile, route, destination, limit or retention change invalidates it.
4. **Consent:** one explicit affirmative confirmation per bounded batch, pinned to its canonical proposal digest, ordered member preview digests and attempt IDs. Each invocation receives a delegated `PersonalLocalConsentRecord` derived from that grant and validated by the existing single-source gate. Refusal or changed source/profile/limit fails before invocation.
5. **Progress/interruption/recovery:** report producer-observed events with source identity/revision, attempt, phase and actual completed/total windows where available. Interruption is terminal for that attempt and never reports success. On continuation, revalidate the original batch grant and durable member records; reuse only a verified SUCCEEDED member. Restart an interrupted source with a distinct attempt covered by the same still-valid grant. Do not claim encoding resumed within the source. No automatic retry; changed scope needs a new proposal and consent.
6. **Publish result:** accepted/rejected member IDs with verification reason codes, immutable `snapshot_sha256`, member count, compatibility digest, and retention horizon. Publish only members verified through the existing Personal Local artifacts verifier. Partial acceptance requires explicit operator choice against the previewed scope; it cannot be presented as full coverage.
7. **Search/reopen:** `inspect`/`preview` the published digest, then a separately existing snapshot-bound query authorization and runtime identity. Return query ID/digest, snapshot digest, source/revision/digest, occurrence binding, stream, source-native PTS interval and timebase, evidence class, and binding eligibility. Reopening after restart uses that exact authorization and snapshot; it does not rebuild or silently switch route.

Refusal envelope: `status=REFUSED`, stable bounded `error_code`, affected source/attempt if known, `retryable` only when the existing producer proves it, and a concrete operator action. Never expose private model locators or imply source-access rights from folder visibility.

## Evidence and identity rules

- Keep the approved evidence classes distinct: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status value, not evidence.
- Query hits retain their source-native PTS, timebase numerator/denominator, stream, revision and source digest. Do not fabricate sub-second/frame-accurate timing or equate semantic similarity scores with A11 scores.
- Preserve source media. Never delete, rewrite, canonicalize, exclude, demote, or scheduler-skip a source because of duplicate/match output. Duplicate occurrences remain separate identities and coverage rows.
- Every derived record remains bound to source revision/digest, attempt/run, artifact provenance, profile/tool/configuration identity, evidence state, policy/consent scope and retention. A path is a locator, not identity.
- Build consent covers only the exact previewed processing set and route. Query authorization remains separately snapshot- and runtime-bound. Neither implies the other; no implicit auth inheritance.

## A21 implementation boundary and tests

The bounded producer extension owns `src/vip_fvs/personal_local_video.py` and `src/vip_fvs/cli_personal_local_library.py`; tests own `tests/vip_fvs/integration/test_personal_local_library_cli.py` and `tests/vip_fvs/unit/test_personal_local_video.py`. No queue, database, persistent scheduler, background worker, or general orchestration subsystem is in scope. The exact candidate paths are:

- `src/vip_fvs/cli_personal_local_library.py`
- `src/vip_fvs/personal_local_video.py`
- `tests/vip_fvs/integration/test_personal_local_library_cli.py`
- `tests/vip_fvs/unit/test_personal_local_video.py`

Generated acceptance must execute the actual Personal Local workflow producer for at least two sources using deterministic encoders, one batch consent, attributed events, an interruption between source attempts, completed-member reuse without re-encoding, safe distinct-attempt restart, verified publication, and persistent reopen/search. Also cover stale grant/source/profile/limit refusal, invalid delegated binding, and truthful event counts. A fake producer is not acceptance evidence. Do not execute the protected EG2 runtime. The assigned focused test command is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts:tests/vip_fvs/unit:tests/vip_fvs/integration /Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration/test_personal_local_library_cli.py tests/vip_fvs/unit/test_personal_local_video.py
```

No edits to shared contracts, `cli.py`, A11/A12 source or tests, schemas, runtime/provider/model configuration, or desktop/MCP composition are authorized by this amendment. If the requested workflow cannot be implemented using the existing authorized producer and verifier, stop and issue a contract delta; do not add another writer or invent an adapter. Do not commit/push until the parent reviews the candidate.

## Downstream handoffs

- **A22:** receives the selected Personal Local route, exact preview/consent binding, verified member list, immutable snapshot ID, declared/missing coverage and cost receipt. A22 independently inspects/adopts only admitted members; this amendment does not authorize its release-R build or admission operations.
- **B22:** receives the snapshot/query contract and source-attributed hits; it must preserve route identity, score semantics, snapshot identity, PTS/timebase and missing-source state. No A11/A12 score parity claim.
- **D21 / D22:** receive capability and status envelope for browse, preview, query, inspect, save/reopen/seek. Existing bridge/native ownership remains with D21/D22; A21 does not edit bridge or Swift code. Stale replies and missing authority remain explicit.
- **E12:** may compare direct and MCP requests only against the same Personal Local snapshot, profile, original query and tie rules under its own release. It receives no permission to rewrite queries, inherit build consent, or compare A11 rankings.

The plan dependencies remain: A21 after A11; A22 after A12, A21, B12, C11; B22 remains its own retrieval prerequisite; D21 consumes A21 as one input and D22 follows D21 plus A21. E12 follows E11 and B22. A contract change affecting A11/A12, B22, bridge, native UI or MCP invalidates in-flight descendants that consumed the old contract; mark them `STALE_IN_FLIGHT` and reconcile before integration. No shared contract edits are made here.

## Rejected alternatives and reconsideration

- **Direct A11-to-A12 reuse:** rejected; generation, compatibility, artifact, temporal, completion and authorization contracts differ.
- **Evidence-preserving adapter:** rejected under current authority; it would need a newly specified and verified derivation for Personal Local windows, completion/seal/retention and authorization. Existing A11 outputs cannot prove them.
- **Dual indexing or score fusion:** rejected; duplicates decode/embed/index work and creates incomparable generation and score semantics without product approval.
- **Single-source `personal-local-run` as the complete first-use product:** rejected because it cannot represent a folder batch, compare coverage/cost across the chosen set, or provide the one-consent/multiple-invocation contract. Reopen if product scope is explicitly narrowed to one source per library context with a consent per run.
- **Personal Local first-use with one route per context:** retained as the bounded architecture. Reconsider the implementation boundary if an approved producer adds verifiable batch-to-attempt consent binding, observed events and bounded resume; if repeated processing is unacceptable; or if a later approved common generation contract preserves both routes' identity and evidence semantics.

## A21-C2 producer-contract extension design (VIP-RUL-204)

**Status:** design active; A21 acceptance remains pending. The generated Personal Local first-use journey must use the existing Personal Local producer and accepted consent semantics. The earlier fake producer and fake batch-consent tests are scaffolding only and are not acceptance evidence. No EG2 runtime, protected model asset, real source, provider, or operational execution is authorized or used.

### Existing seams and limits observed

- `PersonalLocalConsentRecord` in `src/vip_fvs/personal_local_video.py` binds one preview digest; the delegated form binds one attempt ID. `open_personal_local_construction_gate` consumes that record for one producer invocation.
- `run_personal_local_video_workflow` in the same module validates those pins, prepares one workload, constructs the controlled runtime, and synchronously encodes windows. It currently emits no caller-visible per-window lifecycle observations and hard-wires the controlled EG2 loader.
- `video_persistence.open_video_revision`, `append_video_window`, and the per-window outcome records persist committed work under the exact immutable `VideoIdentity`. `resume_video_finalization` only resumes a finalization already begun; it does not continue encoding after an interrupted build. Resume must first inspect and validate committed window outcomes against the unchanged identity and may only append pending expected windows in ordinal order. An unrecognized or inconsistent state must fail closed.
- `publish_library_snapshot` and `verify_library_member` remain the admission boundary. Only verified producer terminal/completion evidence may become an A12 member; a batch interruption cannot publish success for unfinished members.

### Minimal extension and ownership requested

The following exact write set is proposed for Architect adjudication; no production file outside it is authorized by this design:

| Path | Bounded responsibility |
|---|---|
| `src/vip_fvs/personal_local_video.py` | Add a batch-consent envelope that pins the immutable batch proposal digest and source revision/occurrence list, and safely derives existing per-attempt delegated consent records; expose truthful producer lifecycle observations at existing source/window boundaries; permit deterministic encoder injection for generated tests while retaining the existing controlled runtime as the default production path. Preserve the single-source authorization checks. |
| `src/vip_fvs/cli_personal_local_library.py` | Connect generated folder proposal/preview, one explicit acceptance, per-source attempt IDs, the existing Personal Local producer, interruption/continuation validation, and existing verified publication. Record only observed events and real counts; never synthesize percentages or repeat a completed member. |
| `tests/vip_fvs/unit/test_personal_local_video.py` | Cover batch consent binding/derivation, event attribution, mismatched proposal/source/attempt denial, and safe producer restart using generated inputs and deterministic encoder injection. This is the exact focused producer unit-test path authorized by VIP-RUL-205. |
| `tests/vip_fvs/integration/test_personal_local_library_cli.py` | Exercise one-consent generated multi-source flow through the actual supported Personal Local producer with deterministic encoders, forced interruption between sources, completed-member reuse, safe restart of the interrupted source under a distinct attributable attempt, verified publication, reopen/search, and refusal on changed proposal/profile/limits or invalid recovery state. |

No new queue, scheduler, generic workflow engine, parallel index, standalone authorization store, or unrelated source/test ownership is proposed. The batch grant must be the sole user confirmation; its derivation into per-attempt records must preserve exact proposal scope and distinct attempt IDs without prompting once per source. The deterministic encoder seam injects an encoder into the existing producer, not a replacement fake producer.

### Recovery disposition

VIP-RUL-205 requires completed-member reuse and batch-level continuation. After a source has completed and been legitimately admitted, later invocation must reuse its exact verified member without re-encoding. If a later source is interrupted, the batch must continue under its original valid grant and remaining limits. The interrupted source may be safely restarted under a fresh distinct attempt when the existing attempt rules allow it; it must never be described as continuing from an encoding checkpoint. Mid-source, per-window continuation is conditional on existing durable support and is not a product prerequisite. `resume_video_finalization` remains post-build finalization only. Do not add a parallel journal or checkpoint engine.

### Consumers, tests, rejected alternatives

- **A21 consumer:** the operator receives a batch proposal digest, one consent reference, source/attempt-bound `STARTED`, measured window progress where the existing producer can report it, terminal disposition, continuation reference, and explicit completed/incomplete coverage. No progress percentages are emitted unless the producer measures those units.
- **D22 consumer:** the consumer receives the admitted snapshot identity only after successful verification; during interruption it receives incomplete coverage and a resumable batch reference, never a false completed snapshot. This changes no Bridge/Swift ownership and must be reconciled with D22 before handoff.
- **Acceptance evidence:** actual producer path, generated multi-source inputs, deterministic encoders, one consent, distinct attempts, observed progress, process interruption between source invocations, continuation without rebuilding completed sources, safe attributed restart of the interrupted source, refusal on stale pins, and A12-verified publication/reopen/search. No EG2, protected runtime, real media, or model/provider activity.
- **Rejected:** per-video consent prompts (contradicts one bounded batch grant); wrapper-only fake producer (does not exercise the existing producer); blind whole-batch rerun (duplicates completed work); inferred percentages (unobserved); new queue/database/workflow framework (outside bounded seam); resuming finalization as if it resumed encoding (false—the helper only finalizes complete persisted work).

Six-cycle refinement for this extension: (1) freeze actual outcome as first-use through Personal Local; (2) retain one producer and derive per-attempt authority only from exact batch consent; (3) bind every attempt/event to source identity and immutable proposal; (4) reuse current revision persistence and A12 admission, adding no second index; (5) require completed-member reuse and batch continuation, permit safe distinct-attempt restart for the interrupted source, and keep per-window continuation conditional; (6) freeze generated-only acceptance with injected encoders and leave EG2/live operation untouched.

**Requested next decision:** approve or revise this exact write set. Until then, A21-C2 remains design-only outside the already authorized A21 paths.

### Supersession and continuation under VIP-RUL-205/206/207

The preceding “Requested next decision” and conditional implementation-release text are historical RUL-197/RUL-204 status and are superseded. VIP-RUL-205 approved the exact producer/test path extension recorded above; VIP-RUL-206 directed its implementation and generated acceptance without another design approval cycle. This supersession does not lift the protected-runtime, real-source, provider, production, or operational holds. A21 acceptance still requires actual generated-source execution through the producer, continuation, completed-member reuse, verified publication, reopen and search, followed by independent exact-candidate verification.

VIP-RUL-207 accepts the preflight design direction and requires complete preflight across all ordered members, including workload temporal/stream identity, before the first producer invocation. Execution must revalidate each member immediately before use and account for consumed encoding attempts from existing durable attempt evidence so a restart cannot reset the consented resource budget. Exact implementation acceptance and A21 release remain pending until the actual generated two-source acceptance and independent candidate review pass.

## Release assessment

RUL-197 freezes the single-route batch proposal and permits only generated fixtures/model-free doubles for A21 engineering. The implementation boundary remains blocked for producer-connected batch consent and progress/recovery: current authorization is single-preview/single-attempt and current producer output has no intermediate event stream or resume operation. **Conditional implementation release: limited to deterministic generated-fixture orchestration and missing-capability refusal tests within the four listed paths.** Do not wire real producer invocations or claim a usable folder workflow until the consent mapping, producer events and recovery capability are separately approved and verified. If that requires shared contracts or paths outside this task, mark consumers `STALE_IN_FLIGHT` and return a controlled scope/contract amendment.

### VIP-RUL-210 limit-semantics reconciliation

For the approved generated batch continuation, `max_wall_clock_seconds` and the single-source `constructor_budget` are per-attempt ceilings: the producer's run-local accounting starts with each distinct attempt, applies its deadline during that attempt, and validates that attempt's completion accounting against the same limit. Sampled RSS, MPS-driver, and temporary-storage ceilings are likewise checked for each applicable attempt; they do not assert aggregate resource use across attempts. By contrast, `encoding_budget` / `max_encoded_inputs` is the cumulative member allowance across the finite attempt IDs in the immutable grant. Continuation must count durable build and query encoding attempts from both failed and successful attempts before starting another attempt. The grant's attempt-ID list is finite and unchanged. Retention policy remains pinned per member, with artifact/storage bounds enforced at their already-declared scope. These interpretations preserve the existing producer contract; they do not add a cumulative wall-clock budget or a new accounting subsystem.
