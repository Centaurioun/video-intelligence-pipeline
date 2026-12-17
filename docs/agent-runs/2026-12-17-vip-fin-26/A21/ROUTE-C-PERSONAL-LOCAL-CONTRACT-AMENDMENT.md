# VIP-FIN-26 A21 Route C contract amendment

**Disposition:** RUL-197 amendment, docs-only. It sets the bounded Personal Local Route C proposal and implementation boundary; it does not amend shared schemas or authorize real-source/model/provider operations. Generated-fixture-only engineering may proceed only after the parent releases the plan. Prepared in native A21 thread `01a283dc-f0d4-76c3-ad85-fd1f83a30b25` on branch `codex/vipfin26-a21-20261217`, based on `f0f2238a063a93f9da214907b0abcf28aef00896`.

## Contract decision

For a declared library context, this route uses one producer and one index format: the existing persistent Personal Local video-window producer, followed by the existing verified Personal Local snapshot publisher and snapshot search session. It does not convert an A11 semantic index, run A11 and Personal Local side by side, inherit authorization across routes, or compare their scores.

One library context has a pinned route (`PERSONAL_LOCAL_VIDEO_WINDOW`), source set, source revisions and digests, processing profile, and resulting snapshot identity. Changing route or source scope creates a new preview and requires fresh consent. Repeated decode/embed/index work is expected when a source is processed by this route; its cost is disclosed in preview. The CLI cannot claim that an A11 build is reused.

**Hard subsystem gaps:** the existing `PersonalLocalConsentRecord` and `personal-local-run` bind one authorization to one preview digest and one attempt ID. RUL-197 requires one explicit consent for a bounded batch, with each individual invocation provably covered. The current contract has no batch-to-attempt authorization mapping; A21 may not synthesize child consent records or silently inherit authorization. Also, `personal-local-run` emits a delegated-authorization notice and a terminal JSON result, but no observed intermediate producer progress/event stream; A21 may not invent percentages or claim producer progress from its own loop. The current producer exposes no resume command. These gaps need an owner-approved existing contract/capability or a separately scoped contract amendment before connecting a real batch. The approved A21 code/test packet is limited to generated fixtures and deterministic doubles. No real-source, model/provider, or operational execution follows.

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
4. **Consent:** one explicit affirmative confirmation per bounded batch, bound to the full preview digest, exact source/revision/digest and inventory-revision set, route, purpose, profile, output destination, processing/reprocessing, retention, limits and expiry. Every per-source producer invocation must be covered by a verifiable mapping to this one consent. Refusal or stale scope stops before invocation. The current single-preview/single-attempt consent cannot implement this batch invariant; do not create per-run records from it without an approved derivation contract.
5. **Progress/interruption/recovery:** report only observed producer events and receipts, with attempt IDs, per-member terminal disposition, exact completed/total count, event timestamp, reason and next operator action. If the producer supplies no intermediate event, report `PROGRESS_NOT_OBSERVED` while running; do not infer a percent or label a coordinator message as producer progress. Interruption never reports success or publishes partial members. Resume is allowed only when frozen profile, source identities/digests, output destination, resource limits and retention still validate against the original batch. Added or rebuilt sources, changed profile or invalid limits require revised preview and fresh batch consent. Do not automatically retry. Current producer has no resume interface, so expose no resume behavior until a bounded existing recovery contract is verified.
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

The minimum A21 orchestration owner is `src/vip_fvs/cli_multi_source.py`; the existing consumer seam remains in `src/vip_fvs/cli_personal_local_library.py`. Tests remain in the two assigned integration files. No queue, database, persistent scheduler, background worker, or general orchestration subsystem is in scope. The exact candidate paths are:

- `src/vip_fvs/cli_multi_source.py`
- `src/vip_fvs/cli_personal_local_library.py`
- `tests/vip_fvs/integration/test_multi_source_operator.py`
- `tests/vip_fvs/integration/test_personal_local_library_cli.py`

Tests use generated fixtures only and deterministic/model-free producer-event doubles. They must cover deterministic batch membership/status, unsupported/unavailable entries, proposal/preview digest invalidation for source, inventory revision, profile, destination, limits and retention; consent refusal before any producer invocation; one batch consent covering explicitly mapped per-member invocation records; progress based only on observed events; interruption with actionable refusal when resume prerequisites do not validate; verified publication; partial-coverage disclosure; persistent reopen/query; source PTS/timebase and evidence class; and no A11 conversion, dual indexing, implicit authorization inheritance, or score comparison. Until the producer exposes the needed consent mapping and event/recovery interface under approved authority, test these as missing-capability refusals, not successful live execution. The assigned test command is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts /tmp/vipfin26-a11-py313/bin/python -m pytest -q -p no:cacheprovider tests/vip_fvs/integration/test_multi_source_operator.py tests/vip_fvs/integration/test_personal_local_library_cli.py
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

## Release assessment

RUL-197 freezes the single-route batch proposal and permits only generated fixtures/model-free doubles for A21 engineering. The implementation boundary remains blocked for producer-connected batch consent and progress/recovery: current authorization is single-preview/single-attempt and current producer output has no intermediate event stream or resume operation. **Conditional implementation release: limited to deterministic generated-fixture orchestration and missing-capability refusal tests within the four listed paths.** Do not wire real producer invocations or claim a usable folder workflow until the consent mapping, producer events and recovery capability are separately approved and verified. If that requires shared contracts or paths outside this task, mark consumers `STALE_IN_FLIGHT` and return a controlled scope/contract amendment.
